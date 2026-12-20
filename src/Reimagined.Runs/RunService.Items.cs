namespace Reimagined.Runs;

/// <summary>An equipped item with the raw Item.ModelMain / ModelSub (u64 as decimal text) so the protocol front needs no item table.</summary>
/// <summary>E21 stat pipeline: equipped TC item rows (HQ flag, slot) and the character's Tribe row (a class: store reads return classes).</summary>
/// <summary>E24: Condition (0..30000) of the stack; 0 = broken, the piece gives no stats (T3 consolegameswiki, see docs).</summary>
public sealed record EquippedPiece(int ItemId, bool Hq, int Slot, int Condition = 30000);
public sealed record EquippedGearView(List<EquippedPiece> Gear, int Tribe);
public sealed record EquippedModel(int Slot, int ItemId, string MainModel, string SubModel, bool Hq)
{
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public ItemLook? Look { get; init; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? GlamourMain { get; init; }
    [System.Text.Json.Serialization.JsonIgnore(Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull)]
    public string? GlamourSub { get; init; }
}

/// <summary>What one inventory call did: the result, the equipped models after it, the current job and level, and any loot lines.</summary>
public sealed record InventoryOutcome(InventoryResult Result, List<EquippedModel> Equipped, string Job, int Level, long Gil,
    List<LootDrop>? Loot = null, List<string>? Notes = null);

/// <summary>The whole inventory for the login batches: every occupied slot (gil included as container 2000 slot 0), item level, equipped models.</summary>
public sealed record InventorySnapshot(List<SlotChange> Slots, long Gil, int ItemLevel, List<EquippedModel> Equipped, string Job, int Level, List<string> Notes);

/// <summary>
/// TC container/slot inventory of the original-client route (docs/original-client-inventory-packets.md). New file: the persistence is
/// Career.ClientInventory, gil stays Career.Gil, and the rules equipment (Career.Equipment/OwnedEquipment) is kept in step for the items the rules know.
/// </summary>
public sealed partial class RunService
{
    private ItemCatalog? items;
    private StarterData? starters;
    private LootTable? lootTable;
    private bool starterTestKit;
    private bool mirrorRules = true;

    /// <summary>Attach the item data (host start-up). testKit = implementation_choice test aid: new inventories also get the level-1 recommended pieces in the armoury.</summary>
    public void AttachItems(ItemCatalog itemCatalog, StarterData starterData, LootTable? loot = null, bool testKit = false, bool mirrorToRules = true)
    {
        items = itemCatalog; starters = starterData; lootTable = loot; starterTestKit = testKit; mirrorRules = mirrorToRules;
    }

    private InventoryRules ItemRules() => new(items ?? throw Error("items-unavailable"));

    /// <summary>The career's inventory (created on first use: starter gear, or a migration of the rules' own equipment/owned/inventory records).</summary>
    private ClientInventory InventoryOf(Career career, InventoryRules rules, List<string> notes)
    {
        if (career.ClientInventory is null)
        {
            var inv = new ClientInventory { Gil = career.Gil };
            var abbr = career.OriginalClass;
            notes.AddRange(StarterGear.Seed(inv, rules, starters ?? throw Error("items-unavailable"), abbr, career.Appearance.RaceId, career.Appearance.Gender, starterTestKit));
            // existing careers: what the rules already record wins over the generic starter gear
            var natives = catalog.NativeItems;
            foreach (var (slotName, key) in career.Equipment)
            {
                if (LegacyItemIds.ToTcId(key, natives) is not { } tc || rules.Items.Find(tc) is not { Slots.Count: > 0 } row ||
                    !rules.Items.UsableBy(row, career.SelectedJobId) && !rules.Items.UsableBy(row, abbr)) { notes.Add($"migration: equipment {slotName}={key} has no usable TC item"); continue; }
                var slot = slotName == "ring" ? 11 : row.Slots[0];
                inv.Set(InvContainers.Equipped, slot, new ItemStack { ItemId = tc });
            }
            foreach (var key in career.OwnedEquipment)
                if (LegacyItemIds.ToTcId(key, natives) is { } tc && rules.Items.Find(tc) is { Slots.Count: > 0 } && inv.Count(tc) == 0)
                    rules.Add(inv, tc, 1);
            foreach (var (key, count) in career.Inventory)
            {
                if (LegacyItemIds.ToTcId(key, natives) is { } tc && count > 0 && rules.Items.Find(tc) is not null && rules.Add(inv, tc, count).Accepted) continue;
                notes.Add($"migration: inventory {key} x{count} not mapped to a TC item");
            }
            career.ClientInventory = inv;
            MirrorToRules(career, inv, removeMissing: false);   // a new inventory only adds what the rules did not record yet
        }
        career.ClientInventory.Gil = career.Gil;
        return career.ClientInventory;
    }

    /// <summary>Keep Career.Equipment/OwnedEquipment/PreferredWeapons in step with the equipped container for the items the rules know (NativeItem.SourceItemId or a legacy key).</summary>
    private void MirrorToRules(Career career, ClientInventory inv, bool removeMissing = true)
    {
        if (!mirrorRules) return;
        for (var slot = 0; slot < 12; slot++)
        {
            var name = LegacyItemIds.RulesSlot[slot];
            if (inv.Get(InvContainers.Equipped, slot) is not { } st) { if (removeMissing) career.Equipment.Remove(name); continue; }
            var key = LegacyItemIds.ToRulesId(st.ItemId, catalog.NativeItems, career.OwnedEquipment);
            if (key is null)
            {
                if (!(career.Equipment.TryGetValue(name, out var cur) && LegacyItemIds.ToTcId(cur, catalog.NativeItems) == st.ItemId)) if (removeMissing) career.Equipment.Remove(name);
                continue;
            }
            career.OwnedEquipment.Add(key);
            career.Equipment[name] = key;
            if (slot == 0) career.PreferredWeapons[catalog.ProgressionTrack(career.SelectedJobId)] = key;
        }
    }

    private List<EquippedModel> EquippedModels(ClientInventory inv, InventoryRules rules, Career wearer, string? job = null)
    {
        if (!inv.Containers.TryGetValue(InvContainers.Equipped, out var equipped)) return [];
        job ??= wearer.SelectedJobId;
        var context = equipped.Values.Any(s => s.Look is not null) && CosmeticFields.Enabled
            ? new EquipContext(job, Level(wearer, job), wearer.Appearance.RaceId, wearer.Appearance.Gender,
                QuestRules.InitialCompany(wearer.ClientQuests?.Completed)) : null;
        return equipped.Select(e => (Slot: e.Key, Stack: e.Value, Row: rules.Items.Find(e.Value.ItemId)))
            .Where(x => x.Row is not null).Select(x => CosmeticFields.Model(x.Slot, x.Stack, x.Row!, rules.Items, context)).ToList();
    }

    private InventoryOutcome Outcome(Career career, ClientInventory inv, InventoryRules rules, InventoryResult result, List<string> notes, List<LootDrop>? loot = null)
    {
        if (result.Accepted)
        {
            career.Gil = inv.Gil;
            if (result.EquippedChanged) MirrorToRules(career, inv);
        }
        return new InventoryOutcome(result, EquippedModels(inv, rules, career), career.SelectedJobId, Level(career, career.SelectedJobId), career.Gil, loot, notes);
    }

    /// <summary>E21 stat pipeline (read-only): the equipped TC item rows with their HQ flag and the character's Tribe row. Empty before
    /// the inventory exists (the first inventory sync seeds the starter gear).</summary>
    /// <summary>The TC item row (items.json) or null.</summary>
    public ItemRow? FindItem(int itemId) => items?.Find(itemId);

    // Loot and reward weapons can have a valid equipped stack but no legacy equipment key.
    // Only use the actual main hand. Do not grant a catalogue item, ownership or a job.
    public int EquippedFieldWeaponPower(Career career, string job, int level)
    {
        if (!mirrorRules || items is null || career.Equipment.ContainsKey("weapon") ||
            career.SelectedJobId != job || career.ClientInventory is not { } bag ||
            bag.Get(InvContainers.Equipped, 0) is not { Quantity: 1, Condition: > 0 } stack ||
            items.Find(stack.ItemId) is not { } row || row.LevelEquip < 1 || row.LevelEquip > level ||
            row.MainModel == 0 || row.Slots is not [0] || row.Blocked.Any(slot => slot != 1) ||
            !items.UsableBy(row, job) || !items.CanWear(row, career.Appearance.RaceId, career.Appearance.Gender) ||
            row.GrandCompany != 0 && row.GrandCompany != QuestRules.InitialCompany(career.ClientQuests?.Completed))
            return 0;
        if (bag.Get(InvContainers.Equipped, 1) is { } offhand &&
            (row.TwoHanded || items.Find(offhand.ItemId) is not { } other || other.Blocked.Contains(0)))
            return 0;
        return Math.Max(0, Math.Max(row.Phys, row.Mag));
    }

    public EquippedGearView EquippedGear(string ownerId, string characterId) => store.Read(state =>
    {
        var career = Own(state, ownerId, characterId);
        var gear = career.ClientInventory?.Containers.GetValueOrDefault(InvContainers.Equipped)?
            .Where(e => items?.Find(e.Value.ItemId) is not null).Select(e => new EquippedPiece(e.Value.ItemId, e.Value.Hq, e.Key, e.Value.Condition))
            .OrderBy(x => x.Slot).ToList() ?? [];
        return new EquippedGearView(gear, career.Appearance.TribeId);
    });

    /// <summary>Create the inventory when missing and return all of it (login batches). Persisted: the first call seeds the starter gear.</summary>
    public InventorySnapshot GetInventorySnapshot(Operation operation) => store.Mutate(operation,
        new { kind = "inventory-snapshot", operation.CharacterId }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var slots = inv.Flatten().OrderBy(k => k.Key.Item1).ThenBy(k => k.Key.Item2)
                .Select(k => new SlotChange(k.Key.Item1, k.Key.Item2, k.Value.ItemId, k.Value.Quantity, k.Value.Hq, k.Value.Condition, false) { Look = k.Value.Look }).ToList();
            return new InventorySnapshot(slots, career.Gil, rules.ItemLevel(inv), EquippedModels(inv, rules, career), career.SelectedJobId, Level(career, career.SelectedJobId), notes);
        });

    // The original-client route uses the physical crystal, not the virtual equipment key alone.
    public bool OriginalSoulCrystals { get; set; }

    private JobQuestDefinition? SoulPromotion(int id) => catalog.JobQuests.FirstOrDefault(q =>
        q.Kind == "promotion" && q.QuestId == id && q.SoulCrystalItemId > 0 &&
        catalog.Jobs.Any(j => j.Id == q.TargetJobId && j.BaseJobId == q.BaseJobId));

    private bool SoulRequirements(Career c, JobQuestDefinition q) =>
        c.UnlockedJobs.Contains(q.BaseJobId) && Level(c, q.BaseJobId) >= q.RequiredLevel &&
        (q.RequiredMsqId == 0 || c.ClientQuests?.Completed.Contains(q.RequiredMsqId) == true) &&
        (q.RequiredClassQuestId == 0 || c.ClientQuests?.Completed.Contains(q.RequiredClassQuestId) == true ||
         (q.AlternativeRequiredClassQuestId > 0 && c.ClientQuests?.Completed.Contains(q.AlternativeRequiredClassQuestId) == true));

    public static bool TouchesSoul(InventoryRequest r) =>
        (r.SrcContainer == InvContainers.Equipped && r.SrcSlot == 13) ||
        (r.DstContainer == InvContainers.Equipped && r.DstSlot == 13);

    // Check against a copy before leaving the field. InventoryOperate checks again at commit time.
    public InventoryOutcome PreviewSoulChange(string ownerId, string characterId, InventoryRequest request, bool blocked) =>
        store.Read(state =>
        {
            var c = Own(state, ownerId, characterId);
            var inv = c.ClientInventory?.Clone() ?? throw Error("inventory-not-loaded");
            var rules = ItemRules();
            if (blocked || !OriginalSoulCrystals || !TouchesSoul(request) || GuardedEntryJob(c.SelectedJobId))
                return Outcome(c, inv, rules, rules.Refuse(inv, "soul-change-unavailable",
                    (request.SrcContainer, request.SrcSlot), (request.DstContainer, request.DstSlot)), []);
            return SoulChange(c, inv, rules, request, [], preview: true);
        });

    private InventoryOutcome SoulChange(Career c, ClientInventory inv, InventoryRules rules, InventoryRequest r, List<string> notes, bool preview = false)
    {
        const int eq = InvContainers.Equipped;
        InventoryOutcome Reject(string why) => Outcome(c, inv, rules,
            rules.Refuse(inv, why, (r.SrcContainer, r.SrcSlot), (r.DstContainer, r.DstSlot)), notes);
        if ((!preview && c.ActiveRunId != null) || r.Op is not ("move" or "exchange")) return Reject("soul-change-unavailable");
        var current = catalog.Job(c.SelectedJobId);
        var parent = current.BaseJobId ?? current.Id;
        var incoming = r.DstContainer == eq ? inv.Get(r.SrcContainer, r.SrcSlot) : inv.Get(r.DstContainer, r.DstSlot);
        var target = parent;
        JobQuestDefinition? recover = null;
        if (incoming != null)
        {
            var q = catalog.JobQuests.FirstOrDefault(x => x.Kind == "promotion" && x.SoulCrystalItemId == incoming.ItemId);
            if (q == null || q.BaseJobId != parent || SoulPromotion(q.QuestId) == null ||
                c.ClientQuests?.Completed.Contains(q.QuestId) != true || !SoulRequirements(c, q))
                return Reject("soul-job-locked");
            if (!c.QualifiedJobs.Contains(q.TargetJobId) || !c.UnlockedJobs.Contains(q.TargetJobId))
            {
                // A report paid before physical promotions were enabled has both ledgers,
                // unlike QuestGrant. Repair only on a successful manual equip, never a preview.
                if (!c.RewardedQuestIds.Contains(q.QuestId)) return Reject("soul-job-locked");
                recover = q;
            }
            target = q.TargetJobId;
        }
        if (recover == null && !c.UnlockedJobs.Contains(target)) return Reject("job-locked");
        var next = inv.Clone();
        var result = rules.Apply(next, r, new EquipContext(target, Level(c, target), c.Appearance.RaceId,
            c.Appearance.Gender, QuestRules.InitialCompany(c.ClientQuests?.Completed)));
        if (!result.Accepted) return Outcome(c, inv, rules, result, notes);
        // No partial swap if the weapon or remaining gear cannot be used by the destination job.
        for (int slot = 0; slot < 13; slot++)
            if (next.Get(eq, slot) is { } part && (rules.Items.Find(part.ItemId) is not { } row || !rules.Items.UsableBy(row, target)))
                return Reject("soul-incompatible-gear");
        if (next.Get(eq, 0) == null) return Reject("soul-weapon-required");
        if (preview) return new InventoryOutcome(result, EquippedModels(next, rules, c, target), target, Level(c, target), c.Gil);
        if (recover != null) RecordOriginalJobQuest(c, recover.QuestId, recover);
        if (target != current.Id) SelectJobEquipment(c, target);
        c.ClientInventory = next;
        return Outcome(c, next, rules, result, notes);
    }

    /// <summary>A client InventoryModify (move, exchange, split, merge, discard). Refusals are results, never exceptions.</summary>
    public InventoryOutcome InventoryOperate(Operation operation, InventoryRequest request) => store.Mutate(operation,
        new { kind = "inventory-op", operation.CharacterId, request }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            if (GuardedEntryJob(career.SelectedJobId) && (TouchesMainHand(request) || TouchesSoul(request)))
                return Outcome(career,inv,rules,rules.Refuse(inv,"hw-entry-mainhand-only",
                    (request.SrcContainer,request.SrcSlot),(request.DstContainer,request.DstSlot)), notes);
            if (OriginalSoulCrystals && TouchesSoul(request)) return SoulChange(career, inv, rules, request, notes);
            var touchesGear = request.SrcContainer == InvContainers.Equipped || request.DstContainer == InvContainers.Equipped;
            if (touchesGear && career.ActiveRunId is not null && !InFieldRun(state, career))
                return Outcome(career, inv, rules, rules.Refuse(inv, "career-change-during-run", (request.SrcContainer, request.SrcSlot), (request.DstContainer, request.DstSlot)), notes);
            var ctx = new EquipContext(career.SelectedJobId, Level(career, career.SelectedJobId), career.Appearance.RaceId, career.Appearance.Gender,
                QuestRules.InitialCompany(career.ClientQuests?.Completed));
            return Outcome(career, inv, rules, rules.Apply(inv, request, ctx), notes);
        });

    /// <summary>
    /// E21 class change by weapon (TC behaviour: equipping another class's main-hand weapon switches the current class). Returns the class to
    /// switch to when <paramref name="request"/> puts a main-hand weapon into the equipped main-hand slot that the current job cannot use but an
    /// already unlocked class can (a guild already joined); null otherwise. Never unlocks anything: only classes in UnlockedJobs qualify.
    /// </summary>
    public string? WeaponClassChangeTarget(Operation operation, InventoryRequest request, bool safeReceipt = false)
    {
        var payload = new { kind = safeReceipt ? "class-change-probe-v2" : "class-change-probe", operation.CharacterId, request };
        // Both operation kinds need a non-null receipt. Old-style probes may already
        // have persisted JSON null before the caller saw an exception. Their own
        // matching receipt alone can be replayed as an empty (non-job) sentinel.
        var job = store.MutateCompatible(operation, payload, state => Probe(state) ?? string.Empty,
            legacyNullResult: safeReceipt ? null : static () => string.Empty);
        return job.Length == 0 ? null : job;

        string? Probe(SaveState state)
        {
            var career = Own(state, operation);
            if (items is null) return null;
            var rules = ItemRules(); var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            (int C, int S)? from = request.DstContainer == InvContainers.Equipped && request.DstSlot == 0 ? (request.SrcContainer, request.SrcSlot)
                : request.SrcContainer == InvContainers.Equipped && request.SrcSlot == 0 && request.Op == "exchange" ? (request.DstContainer, request.DstSlot) : null;
            if (from is null || from.Value.C == InvContainers.Equipped || inv.Get(from.Value.C, from.Value.S) is not { } st || items.Find(st.ItemId) is not { } row)
                return null;
            if (!row.Slots.Contains(0) || items.UsableBy(row, career.SelectedJobId)) return null;
            if (OriginalSoulCrystals && inv.Get(InvContainers.Equipped, 13) != null) return null;
            return career.UnlockedJobs.Where(j => !GuardedEntryJob(j) && catalog.Jobs.Any(job => job.Id == j && job.BaseJobId is null) && items.UsableBy(row, j))
                .OrderBy(j => j, StringComparer.Ordinal).FirstOrDefault();
        }
    }

    /// <summary>E21 original-front-death-durability-v1 (T3 consolegameswiki Gear Durability: 2 % per KO): every equipped item loses 600 of
    /// its 30000 condition (floor 0). killKey makes one KO count once.</summary>
    public const int DurabilityPerKo = 600;
    public InventoryOutcome WearOnDeath(Operation operation, string koKey) => store.Mutate(operation,
        new { kind = "inventory-ko-wear", operation.CharacterId, koKey }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var changed = new List<SlotChange>();
            for (var slot = 0; slot < 14; slot++)
                if (inv.Get(InvContainers.Equipped, slot) is { } st && st.Condition > 0)
                {
                    st.Condition = Math.Max(0, st.Condition - DurabilityPerKo);
                    changed.Add(new SlotChange(InvContainers.Equipped, slot, st.ItemId, st.Quantity, st.Hq, st.Condition, false) { Look = st.Look });
                }
            return Outcome(career, inv, rules, new InventoryResult(true, null, changed, [], false, rules.ItemLevel(inv)), notes);
        });

    /// <summary>Server grant: loot, a reward, a test aid. Gil is item 1.</summary>
    public InventoryOutcome GrantItem(Operation operation, int itemId, int quantity, bool hq = false) => store.Mutate(operation,
        new { kind = "inventory-grant", operation.CharacterId, itemId, quantity, hq }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            return Outcome(career, inv, rules, rules.Add(inv, itemId, quantity, hq), notes);
        });

    public InventoryOutcome ChangeGil(Operation operation, long delta) => store.Mutate(operation,
        new { kind = "inventory-gil", operation.CharacterId, delta }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            return Outcome(career, inv, rules, rules.ChangeGil(inv, delta), notes);
        });

    /// <summary>
    /// Monster loot into the bag from the loot.json BNpcName relations (IC-DROP-1 chances, implementation_choice). Nothing when the BNpcName has no
    /// relation. killKey makes the roll stable and the operation idempotent. A drop that does not fit is skipped and reported in Notes.
    /// </summary>
    public InventoryOutcome GrantEnemyLoot(Operation operation, int bnpcNameId, string killKey) => store.Mutate(operation,
        new { kind = "inventory-loot", operation.CharacterId, bnpcNameId, killKey }, state =>
        {
            var career = Own(state, operation);
            var rules = ItemRules();
            var notes = new List<string>();
            var inv = InventoryOf(career, rules, notes);
            var drops = lootTable?.Roll(bnpcNameId, LootTable.StableSeed("loot/" + operation.CharacterId + "/" + killKey)) ?? [];
            var got = new List<LootDrop>();
            var merged = new Dictionary<(int, int), SlotChange>();
            foreach (var d in drops)
            {
                var r = rules.Add(inv, d.ItemId, d.Quantity);
                if (!r.Accepted) { notes.Add($"loot {d.ItemId} x{d.Quantity} skipped: {r.Reason}"); continue; }
                got.Add(d);
                foreach (var c in r.Changed) merged[(c.Container, c.Slot)] = c;
            }
            var result = new InventoryResult(true, null, merged.Values.OrderBy(c => c.Container).ThenBy(c => c.Slot).ToList(), [], false, rules.ItemLevel(inv));
            return Outcome(career, inv, rules, result, notes, got);
        });
}
