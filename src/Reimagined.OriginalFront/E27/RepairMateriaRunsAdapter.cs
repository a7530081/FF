using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Runs;

namespace Reimagined.OriginalFront.E27;

public static class RepairMateriaRunsAdapter
{
    // ClientInventory.Gil is a [JsonIgnore] working value and can be zero after reload or
    // rollback. Only Career.Gil (snap.Gil) is authoritative. Correct the detached repair view.
    public static RepairView View(InventorySlotView snap) =>
        new(snap.Slots.Select(s => ToSlot(s.Container == InvContainers.Gil && s.Slot == 0
            ? s with { Quantity = (int)Math.Min(snap.Gil, int.MaxValue) } : s)).ToArray(), snap.Gil);

    private static RepairSlot ToSlot(SlotChange s) => new(s.Container, s.Slot, s.ItemId, s.Quantity, s.Hq, s.Condition) { Look = s.Look };

    public static RepairMateriaHost Attach(RunService runs, string project, string owner, Func<string> character,
        Func<RoomWarpState> now, Action<string> say, Action refresh) =>
        new(() => View(runs.ReadInventorySlots(owner, character())), say)
        {
            Server = new Session(runs, project, owner, character, now, say, refresh)
        };

    // Bridge owns one session. Talk is only an observation. It never authorizes a purchase.
    internal sealed class Session(RunService runs, string project, string owner, Func<string> character,
        Func<RoomWarpState> now, Action<string> say, Action refresh)
    {
        private sealed record Contact(string Character, int Territory, long Target, Vector3 Position);
        private Contact? contact;
        private NpcRepairQuote? quote;
        private readonly Lazy<RepairMateriaCatalog> materia = new(() => RepairMateriaCatalog.Load(project));

        private static bool Allowed(RoomWarpState s) =>
            !s.InCombat && !s.InDuty && !s.DeathReturning && !s.Mounted && !s.ZonePending;

        // event_flow.py uses type 1 plus the layout instance for ENpc Talk. Restrict this route to
        // unambiguous always-present repair workers and the QuestHost six-unit interaction guard.
        internal bool Observe(long? target)
        {
            quote = null;
            contact = null;
            if (target is not { } t || (t >> 32) != 1 || (uint)t == 0) return false;
            var s = now();
            if (!Allowed(s) || s.Territory <= 0) return false;
            var path = Path.Combine(project, "data", "original-client", "npcs", $"{s.Territory}.json");
            if (!File.Exists(path)) return false;
            using var stream = File.OpenRead(path);
            using var doc = JsonDocument.Parse(stream);
            var root = doc.RootElement;
            if (root.GetProperty("schema").GetString() != "original-client-npcs/1" ||
                root.GetProperty("territory").GetInt32() != s.Territory) return false;
            var found = root.GetProperty("npcs").EnumerateArray()
                .Where(n => n.TryGetProperty("instanceId", out var id) && id.ValueKind == JsonValueKind.Number &&
                    id.TryGetUInt32(out var instance) && instance == (uint)t).Take(2).ToArray();
            if (found.Length != 1 || found[0].GetProperty("spawn").GetProperty("policy").GetString() != "standing" ||
                !found[0].GetProperty("handlers").EnumerateArray().Any(h =>
                    h.GetProperty("kind").GetString() == "CustomTalk" &&
                    h.GetProperty("handlerId").GetInt32() == RepairMateriaHost.RepairNpcHandler)) return false;
            var p = found[0].GetProperty("position");
            var position = new Vector3(p[0].GetSingle(), p[1].GetSingle(), p[2].GetSingle());
            if (!(Vector3.DistanceSquared(s.Feet, position) <= 36)) return false;
            contact = new Contact(character(), s.Territory, t, position);
            return true;
        }

        private Contact VerifyContact()
        {
            var s = now();
            if (contact is not { } npc || npc.Character != character() || npc.Territory != s.Territory ||
                !Allowed(s) || !(Vector3.DistanceSquared(s.Feet, npc.Position) <= 36))
            {
                contact = null;
                quote = null;
                throw new RuleException("stale-npc", "Repair contact is no longer valid.");
            }
            return npc;
        }

        // Server-only hook. No message grants this authority. A future measured dialogue must
        // bind its own actor and target and return this one-use key with its authoritative price.
        internal NpcRepairQuote OfferAfterVerifiedDialogue(string actor, long target,
            IReadOnlyList<RepairTarget> targets, Func<SlotChange, long?> serverPrice)
        {
            quote = null;
            var npc = VerifyContact();
            if (npc.Target != target || npc.Character != actor)
                throw new RuleException("dialogue-mismatch", "Repair dialogue does not match the player and NPC.");
            return quote = runs.QuoteNpcRepair(owner, actor, target, targets, serverPrice);
        }

        internal RepairCommitResult Confirm(string key, IReadOnlyList<RepairTarget> targets)
        {
            var npc = VerifyContact();
            if (quote is not { } q) return new(false, "dialogue-open", [], 0);
            if (q.Key != key || q.Character != npc.Character || q.Npc != npc.Target || !q.Targets.SequenceEqual(targets))
                return new(false, "quote-mismatch", [], 0);
            quote = null;
            var result = runs.ConfirmNpcRepair(q);
            // A second request can never replay this quote, even after the worker is revisited.
            runs.WhenDurable(result.Revision).GetAwaiter().GetResult();
            if (result.Changed.Any(s => s.Container == InvContainers.Equipped))
            {
                try { refresh(); }
                catch (Exception ex) { say($"repair: committed, refresh failed ({ex.GetType().Name})"); }
            }
            return new(true, null, result.Changed.Select(ToSlot).ToArray(), result.Gil);
        }

        internal string MeldRefusal(JsonObject m, out RepairMateriaCatalog.Preview? preview)
        {
            preview = null;
            if (m["gear"] is null && m["materia"] is null) return "materia-open";
            if (!RepairMateriaHost.TryTarget(m["gear"], out var gear) ||
                !RepairMateriaHost.TryTarget(m["materia"], out var stone)) return "bad-target";
            return materia.Value.Check(runs.ReadInventorySlots(owner, character()), gear, stone, runs.FindItem, out preview);
        }
    }
}
