using Reimagined.Runs;

internal static class ArtisanHandInChecks
{
    internal static void Run(string project, string scratch, ItemCatalog items, StarterData starters, QuestCatalog original,
        Func<Operation> op, Action<bool, string> check, Func<RunService, Career> get,
        Action<RunService, ArtisanClass> learn, Func<RunService, int, InventoryRequest> equip)
    {
        var prior = Environment.GetEnvironmentVariable("OF_DOH_HANDIN");
        try
        {
            const string approved = ArtisanExchangeMatrix.Approved;
            Environment.SetEnvironmentVariable("OF_DOH_HANDIN", approved);
            var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
            jobs.AttachArtisans(project, items);
            var data = jobs.Artisans!;
            var intros = data.WithIntroductions(original);
            var verified = data.HandIns.Where(h => h.SupportsSingleExchange).Select(h => h.Quest.Id).ToArray();
            var quests = data.WithHandIns(intros, verified);
            check(data.HandIns.Count == 33 && verified.Length == 32 && quests.Find(66149) is null &&
                quests.Quests.Count == original.Quests.Count + 54, "hand-in registration");
            try
            {
                data.WithHandIns(intros, data.HandIns.Select(h => h.Quest.Id).ToArray());
                throw new InvalidDataException("ambiguous double trade accepted");
            }
            catch (ArgumentException) { check(true, "ambiguous trade must remain unregistered"); }
            check(data.HandIns.Count(r => r.QualityFilter == "NUM_OF_ITEMS_FILTER_NQ_AND_HQ") == 6, "multi-piece filter");
            check(data.HandIns.Count(r => r.RewardStains.Count > 0) == 11, "stained grants");
            try
            {
                Environment.SetEnvironmentVariable("OF_DOH_HANDIN", "65676");
                data.WithHandIns(intros, [65676]);
                throw new InvalidDataException("missing prerequisite accepted");
            }
            catch (ArgumentException) { check(true, "chain cannot skip a prerequisite"); }
            finally { Environment.SetEnvironmentVariable("OF_DOH_HANDIN", approved); }

            RunService Open(string tag)
            {
                var service = new RunService(jobs, Path.Combine(scratch, $"hand-{tag}.json"), saveMode: SaveMode.Deferred);
                service.AttachQuests(quests);
                service.AttachItems(items, starters);
                return service;
            }

            void Begin(RunService service, ArtisanClass cls)
            {
                service.CreateCharacter(op(), "THM");
                service.GrantUnlockFlag(op(), "armoury");
                learn(service, cls);
                var first = data.HandIns.Single(q => q.Class == cls && q.Quest.Level == 1).Quest;
                check(!service.QuestAccept(op(), first.Id, first.IssuerNpc).Accepted, "must actually equip the tool");
                var changed = service.ArtisanToolChange(op(), equip(service, cls.ToolItem), true);
                check(changed.Result.Accepted && changed.Job == cls.Job.Id, "tool change");
            }

            static List<ArtisanSelection> Select(InventorySnapshot inventory, ArtisanHandIn route)
            {
                var selected = new List<ArtisanSelection>();
                int remaining = route.Quantity;
                foreach (var slot in inventory.Slots.Where(s => s.Container != InvContainers.Equipped &&
                    s.ItemId == route.ItemId).OrderByDescending(s => s.Hq))
                {
                    int n = Math.Min(slot.Quantity, remaining);
                    selected.Add(new ArtisanSelection(slot.Container, slot.Slot, slot.ItemId, slot.Quantity, n, slot.Hq));
                    remaining -= n;
                    if (remaining == 0) return selected;
                }
                throw new InvalidDataException("test inventory not seeded");
            }

            using (var blocked = Open("full"))
            {
                Begin(blocked, data.Find("CRP")!);
                var route = data.HandIns.Single(h => h.Quest.Id == 65741);
                var q = route.Quest;
                check(blocked.QuestAccept(op(), q.Id, q.IssuerNpc).Accepted, "accept rollback case");
                blocked.GrantItem(op(), route.ItemId, 2);
                var slots = blocked.GetInventorySnapshot(op()).Slots;
                int available = InvContainers.Capacity(3500) + InvContainers.Bags.Sum(InvContainers.Capacity) -
                    slots.Count(s => (s.Container == 3500 || InvContainers.IsBag(s.Container)) && s.ItemId > 0);
                check(blocked.GrantItem(op(), items.StartingWeapons["THM"], available).Result.Accepted, "fill hand-in storage");
                var selection = Select(blocked.GetInventorySnapshot(op()), route);
                var priorCareer = get(blocked);
                var failure = blocked.QuestArtisanHandIn(op(), q.Id, q.ReceiverNpc, -1, selection);
                check(!failure.Accepted && failure.Reason == "reward-bag-full", "refuse full reward " + failure.Reason);
                var after = get(blocked);
                check(after.ClientInventory!.Count(route.ItemId) == 2 && after.ClientQuests!.Active.ContainsKey(q.Id) &&
                    after.Gil == priorCareer.Gil && !after.RewardedQuestIds.Contains(q.Id), "rollback selection after award failure");
            }

            foreach (var cls in data.Classes)
            {
                var job = cls.Job.Id;
                var chain = data.HandIns.Where(entry => entry.Class == cls).OrderBy(entry => entry.Quest.Level).ToArray();
                using (var s = Open(job))
                {
                    Begin(s, cls);
                    foreach (var route in chain)
                    {
                        var q = route.Quest;
                        void Assert(bool ok, string why) => check(ok, $"{q.Id}: {why}");
                        if (!route.SupportsSingleExchange)
                        {
                            Assert(q.Id == 66149 && !s.QuestAccept(op(), q.Id, q.IssuerNpc).Accepted, "ambiguous offer");
                            Assert(s.GrantItem(op(), route.ItemId, route.Quantity).Result.Accepted, "seed blocked exchange");
                            var blockedSlots = Select(s.GetInventorySnapshot(op()), route);
                            var refused = s.QuestArtisanHandIn(op(), q.Id, q.ReceiverNpc, 0, blockedSlots);
                            Assert(!refused.Accepted && refused.Reason == "artisan-hand-in-unverified" &&
                                get(s).ClientInventory!.Count(route.ItemId) == route.Quantity, "ambiguous exchange cannot pay");
                            continue;
                        }
                        if (get(s).Progress[job].Level < q.Level)
                        {
                            Assert(!s.QuestAccept(op(), q.Id, q.IssuerNpc).Accepted, "premature acceptance");
                            // Level-up fixture only. These checks exercise hand-ins, never production yield or grinding.
                            while (get(s).Progress[job].Level < q.Level)
                            {
                                var current = get(s).Progress[job];
                                s.GrantCareerExperience(op(), job, RunService.CareerExperienceToNext(current.Level) - current.Experience);
                            }
                        }
                        var accepted = s.QuestAccept(op(), q.Id, q.IssuerNpc);
                        Assert(accepted.Accepted && accepted.Entry?.Seq == 255, "accept " + accepted.Reason);
                        int choice = q.Rewards.OptionalItems.Count == 0 ? -1 : q.Rewards.OptionalItems.Count - 1;
                        Assert(!s.QuestComplete(op(), q.Id, q.ReceiverNpc, choice).Accepted, "plain completion cannot pay");
                        var material = items.Find(route.ItemId)!;
                        int high = material.CanHq && route.Quantity > 1 ? (route.SelectionSlots == 3 ? 1 : route.Quantity) : 0;
                        if (high > 0) Assert(s.GrantItem(op(), route.ItemId, high, true).Result.Accepted, "seed HQ");
                        int extra = material.Stack > 1 ? 1 : 0;
                        Assert(s.GrantItem(op(), route.ItemId, route.Quantity - high + extra).Result.Accepted, "seed NQ");
                        var selection = Select(s.GetInventorySnapshot(op()), route);
                        Assert(selection.Count == route.SelectionSlots, "slot count");
                        if (high > 0 && route.SelectionSlots > 1)
                            Assert(selection.Any(i => i.Hq) && selection.Any(i => !i.Hq), "mixed equipment selection");
                        var first = selection[0];
                        var before = get(s);
                        QuestOutcome Pay(IReadOnlyList<ArtisanSelection> input) =>
                            s.QuestArtisanHandIn(op(), q.Id, q.ReceiverNpc, choice, input);
                        if (route.SelectionSlots == 1 && high > 1)
                        {
                            var other = s.GetInventorySnapshot(op()).Slots.First(e => e.ItemId == route.ItemId && !e.Hq);
                            Assert(!Pay([first with { Quantity = first.Quantity - 1 },
                                new ArtisanSelection(other.Container, other.Slot, other.ItemId, other.Quantity, 1, false)]).Accepted,
                                "single field cannot imply two selected stacks");
                        }
                        if (route.SelectionSlots == 3)
                            Assert(!Pay([first, first, selection[2]]).Accepted, "duplicate equipment cannot fill two fields");
                        Assert(!Pay([]).Accepted, "no confirmation");
                        Assert(!Pay([first, first]).Accepted, "duplicate slot");
                        Assert(!Pay([first with { Hq = !first.Hq }]).Accepted, "wrong quality");
                        Assert(!Pay([first with { BeforeCount = first.BeforeCount + 1 }]).Accepted, "stale quantity");
                        Assert(!Pay([first with { Quantity = int.MaxValue }]).Accepted, "overspend");
                        Assert(!Pay([first with { Container = InvContainers.Equipped }]).Accepted, "equipped item");
                        Assert(!Pay([first with { ItemId = first.ItemId + 1 }]).Accepted, "wrong item");
                        Assert(!s.QuestArtisanHandIn(op(), q.Id, 0, choice, selection).Accepted, "wrong NPC");
                        if (choice >= 0)
                            Assert(!s.QuestArtisanHandIn(op(), q.Id, q.ReceiverNpc, -1, selection).Accepted, "choice required");
                        Environment.SetEnvironmentVariable("OF_DOH_HANDIN", null);
                        Assert(!Pay(selection).Accepted && !s.QuestComplete(op(), q.Id, q.ReceiverNpc, choice).Accepted, "switch off");
                        Environment.SetEnvironmentVariable("OF_DOH_HANDIN", approved);
                        var held = get(s);
                        Assert(held.ClientInventory!.Count(route.ItemId) == before.ClientInventory!.Count(route.ItemId) &&
                            held.Gil == before.Gil && held.ClientQuests!.Active.ContainsKey(q.Id), "no payment on refusal");
                        var receipt = op();
                        var success = s.QuestArtisanHandIn(receipt, q.Id, q.ReceiverNpc, choice, selection);
                        Assert(success.Accepted && success.Reward != null, "confirmed hand-in " + success.Reason);
                        Assert(s.QuestArtisanHandIn(receipt, q.Id, q.ReceiverNpc, choice, selection).Accepted &&
                            !Pay(selection).Accepted, "once only");
                        var settled = get(s);
                        Assert(settled.ClientInventory!.Count(route.ItemId) == extra &&
                            settled.Gil == before.Gil + q.Rewards.Gil && settled.RewardedQuestIds.Contains(q.Id), "exact payment");
                        if (choice >= 0) Assert(success.Reward!.Items.Contains(q.Rewards.OptionalItems[choice]), "selected award");
                        foreach (var (item, stain) in route.RewardStains)
                            Assert(success.Reward!.Changed.Any(c => c.ItemId == item && c.Look?.Stain1 == stain) &&
                                settled.ClientInventory.All().Any(c => c.Stack.ItemId == item && c.Stack.Look?.Stain1 == stain),
                                "preserve dye");
                    }
                }
                using var reopened = Open(job);
                var c = get(reopened);
                check(c.SelectedJobId == job &&
                    chain.All(r => c.ClientQuests!.Completed.Contains(r.Quest.Id) == r.SupportsSingleExchange) &&
                    c.Progress[job].Level >= chain.Last(r => r.SupportsSingleExchange).Quest.Level, "hand-in progress after restart");
            }
        }
        finally { Environment.SetEnvironmentVariable("OF_DOH_HANDIN", prior); }
    }
}
