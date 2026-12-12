// E27 quest-battle engineering checks (OF_QUEST_BATTLE=instance, default off): QuestBattleInstanceHost.cs through StationTrial.BattleEnter and the
// QuestHost op, on a RunService with the four quest-battle quests installed from definitions-e25d.json into a tmp catalog (none of them is in
// playable.json). The world is a fake port (records the battle the host would start). Nothing here was run in the original client.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

static class QuestBattleInstanceChecks
{
    public static (int Passed, int Total) Run(string project, string tmpRoot)
    {
        var failed = 0; var total = 0;
        void Check(string name, Action body)
        {
            total++;
            try { body(); Console.WriteLine("PASS qb-instance " + name); }
            catch (Exception e) { failed++; Console.WriteLine("FAIL qb-instance " + name + ": " + e.Message); }
        }
        void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
        void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

        var qbDir = Path.Combine(project, "data/original-client/quest-battles");
        var table = QuestBattleInstanceDef.Load(Path.Combine(qbDir, "instance-bindings.json"));
        var ids = new[] { 66086, 65856, 65665, 66005 };
        // tmp catalog: playable.json + the four definitions (gates dropped, no test grant), the E26-testplay trial shape
        var dir = Path.Combine(tmpRoot, "qb-instance-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(dir);
        var playable = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/playable.json")))!.AsObject();
        var defs = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!["quests"]!.AsArray();
        foreach (var id in ids)
        {
            var q = defs.First(x => (int)x!["questId"]! == id)!.DeepClone().AsObject();
            q.Remove("gates"); q["needsTestGrant"] = new JsonArray(); q["order"] = -1; q["prerequisitesInList"] = false;
            playable["quests"]!.AsArray().Add(q);
        }
        var catalogPath = Path.Combine(dir, "playable.json");
        File.WriteAllText(catalogPath, playable.ToJsonString());
        var quests = QuestCatalog.Load(catalogPath);
        var cat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var seq = 0;
        Operation Op() => new("qbi-" + ++seq, "owner", "character");
        RunService Fresh(int questId)
        {
            var s = new RunService(skills, Path.Combine(dir, "careers-" + Guid.NewGuid().ToString("N") + ".json"));
            s.AttachItems(cat, starters); s.AttachQuests(quests, shops); s.CreateCharacter(Op(), "MRD");
            s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, 19).Sum(RunService.CareerExperienceToNext));
            var q = quests.Find(questId)!;
            if (q.Previous.Count > 0) s.QuestGrant(Op(), q.Previous.ToArray());
            True(s.QuestAccept(Op(), questId, q.IssuerNpc).Accepted, $"accept {questId}");
            var d = table[questId];
            for (var guard = 0; guard < 12 && SeqOf(s, questId) != d.PromptSeq; guard++)
                foreach (var n in q.Step(SeqOf(s, questId))!.TargetNpcs) s.QuestTalk(Op(), questId, n);
            Eq(d.PromptSeq, SeqOf(s, questId), $"{questId} at the prompt step");
            return s;
        }
        int SeqOf(RunService s, int quest) => s.GetQuestSnapshot(Op()).Active.FirstOrDefault(e => e.Quest == quest)?.Seq ?? -1;
        string Log(RunService s) => JsonSerializer.Serialize(s.GetQuestSnapshot(Op()));
        JsonObject J(object o) => JsonNode.Parse(JsonSerializer.Serialize(o))!.AsObject();

        (QuestHost Host, QuestBattleInstanceHost Qb, List<string> Said, List<(QuestBattleInstanceDef Def, StoryQuestBattle Story, bool Companions)> World) Make(
            RunService s, string wire = "noenemies", bool duty = true)
        {
            var said = new List<string>(); var world = new List<(QuestBattleInstanceDef, StoryQuestBattle, bool)>();
            var host = new QuestHost(s, _ => Op(), said.Add, _ => { });
            var sw = StationTrial.Parse(null, "instance", wire);
            var qb = new QuestBattleInstanceHost(table, quests, s, _ => Op(), said.Add, QuestBattleInstanceHost.ParseTokens(sw.QbWire))
            {
                DutyOn = () => duty,
                EnterWorld = (d, story, comp) => { world.Add((d, story, comp)); return (null, new QuestBattleSpot(d.HostTerritoryId, 1, 2, 3, 0.5)); }
            };
            var station = new StationTrial(sw, quests, s, _ => Op(), said.Add) { Instance = qb };
            host.StationBattleEnter = station.BattleEnter;
            return (host, qb, said, world);
        }
        JsonObject Enter(QuestHost h, int quest, int qbId, int npc, int eobj = 0) =>
            J(h.Handle(JsonNode.Parse($"{{\"type\":\"quest-op\",\"ctx\":9,\"op\":\"battle-enter\",\"questId\":{quest},\"questBattleId\":{qbId},\"npc\":{npc},\"eobj\":{eobj},\"instance\":0}}")!.AsObject())!);

        Check("instance_mode_is_parsed_and_the_other_modes_keep_their_record", () =>
        {
            Eq("instance", StationTrial.Parse(null, " Instance ").BattleMode, "instance named");
            Eq("", StationTrial.Parse(null, "prompt", "names=candidate").QbWire, "OF_QB_WIRE ignored outside instance mode");
            True(StationTrial.Parse(null, "aid-win", "noenemies") == new StationTrial.Switches(false, "aid-win"), "aid-win record unchanged");
            Eq("names=candidate,noenemies", StationTrial.Parse(null, "instance", " NoEnemies ,names=candidate").QbWire, "tokens sorted, lower case");
            Eq("OF_QUEST_BATTLE=instance, OF_QB_WIRE=noenemies", StationTrial.Parse(null, "instance", "noenemies").Describe(), "describe");
            True(StationTrial.Parse(null, "1").BattleMode is null, "1 stays off");
        });

        Check("binding_table_matches_the_sheets_summary_of_the_spec_and_no_enemy_is_bound", () =>
        {
            Eq(4, table.Count, "four battles");
            var want = new Dictionary<int, (int Qb, int Terr, int Cfc, int Sync, int Host, int Prompt, int Battle, long Pop)>
            {
                [66086] = (37, 270, 335, 8, 141, 1, 2, 0), [65856] = (18, 248, 312, 13, 141, 4, 5, 0), [65665] = (15, 225, 297, 13, 148, 3, 4, 0), [66005] = (29, 272, 333, 13, 134, 4, 5, 0)
            };
            foreach (var (q, w) in want)
            {
                var d = table[q];
                Eq((w.Qb, w.Terr, w.Cfc, w.Sync, w.Host, w.Prompt, w.Battle), (d.QuestBattleId, d.TerritoryTypeId, d.Cfc, d.LevelSync, d.HostTerritoryId, d.PromptSeq, d.BattleSeq), $"{q} row");
                Eq(30, d.TimeLimitMin, $"{q} time limit");
                True(!d.AllBound && d.Enemies.All(e => e.Status == "candidate" && e.BNpcNameId == 0), $"{q}: every enemy is a candidate, none bound");
                var file = QuestBattleDef.Load(Path.Combine(qbDir, d.QuestBattleId + ".json"));
                Eq(file.TerritoryTypeId, d.TerritoryTypeId, $"{q} territory = quest-battles file");
                Eq(file.LevelSync, d.LevelSync, $"{q} level sync = quest-battles file sheet");
                True(file.Waves.SelectMany(x => x).All(e => d.Enemies.Any(b => b.Param == e.Param)), $"{q} every wave member has a binding row");
            }
            Eq(7, table[66086].Enemies.Count, "QB37 seven placements");
            True(table[66086].Enemies.Single(e => e.Boss).CandidateName == "布蘭伽", "QB37 boss candidate name read from the TC sheet");
            True(new[] { 65856, 65665, 66005 }.All(q => table[q].Enemies.Single().CandidateId == 30), "QB15/18/29 candidate 30 (750 kept as an alternative)");
            Eq((198.145, 14.24, 538.12), (table[66086].StartX, table[66086].StartY, table[66086].StartZ), "QB37 start = PopRange 4077155");
        });

        Check("refusals_leave_the_quest_log_byte_identical", () =>
        {
            var s = Fresh(66086); var before = Log(s);
            Eq("quest-battle-needs-duty", (string)Enter(Make(s, duty: false).Host, 66086, 37, 0, 2001853)["reason"]!, "OF_DUTY off");
            var (host, qb, _, world) = Make(s, wire: "");
            Eq("quest-battle-enemies-unbound", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "binding gate without a test token");
            (host, qb, _, world) = Make(s);
            Eq("wrong-battle", (string)Enter(host, 66086, 18, 0, 2001853)["reason"]!, "another battle");
            Eq("prompt-actor-unconfirmed", (string)Enter(host, 66086, 37, 1000740)["reason"]!, "actor not among the candidates");
            qb.Busy = () => true; Eq("quest-battle-busy", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "busy"); qb.Busy = () => false;
            qb.InOpening = () => true; Eq("opening-territory", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "opening"); qb.InOpening = () => false;
            var saved = qb.EnterWorld; qb.EnterWorld = (_, _, _) => ("quest-battle-start-failed", new QuestBattleSpot(0, 0, 0, 0, 0));
            Eq("quest-battle-start-failed", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "world refusal passed on"); qb.EnterWorld = saved;
            Eq("not-active", (string)Enter(host, 65856, 18, 1002955)["reason"]!, "not active");
            Eq(0, world.Count, "no world entry"); True(qb.Current is null && qb.TakePendingEnter() is null, "no battle, no zone-in");
            Eq(before, Log(s), "quest log byte-identical");
        });

        Check("noenemies_entry_changes_nothing_and_asks_the_front_for_the_instanced_zone_in", () =>
        {
            var s = Fresh(66086); var before = Log(s);
            var (host, qb, said, world) = Make(s);
            var r = Enter(host, 66086, 37, 0, 2001853);
            True((bool)r["accepted"]! && (string)r["reason"]! == "enter-instance" && r["entry"] is null, "accepted, no entry (no UpdateQuest)");
            Eq(before, Log(s), "seq=late: the quest log is unchanged by the Yes");
            var z = J(qb.TakePendingEnter()!);
            Eq(("quest-battle-enter", 270, 335, 8, 1800, 0x8006, "none"), ((string)z["type"]!, (int)z["territory"]!, (int)z["cfc"]!, (int)z["levelSync"]!, (int)z["timeLimitS"]!,
                (int)z["handlerKind"]!, (string)z["enemies"]!), "zone-in request");
            True(qb.TakePendingEnter() is null, "taken once");
            Eq(1, world.Count, "one world entry"); True(world[0].Story.Enemies.Count == 0 && world[0].Story.Waves.Count == 0 && !world[0].Companions, "no enemy, no wave, solo");
            True(said.Any(l => l.Contains("prompt Yes by eobj 2001853")), "the prompt actor is logged (L-1)");
            Eq("quest-battle-busy", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "a second entry while one runs");
            Eq(null, qb.Due(), "no time-out at t=0");
            qb.TimeLimitOverrideS = 60; qb.Now = () => 60; Eq("timeout", qb.Due(), "owner test limit");
        });

        Check("loss_timeout_abandon_leave_the_prompt_reofferable", () =>
        {
            foreach (var outcome in new[] { "lost", "timeout", "abandoned", "stalemate" })
            {
                var s = Fresh(66086); var before = Log(s);
                var (host, qb, _, _) = Make(s);
                True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, "enter");
                var r = qb.Result(outcome)!.Value;
                Eq(0, r.Quest.Count, $"{outcome}: no quest answer");
                Eq(outcome == "abandoned" ? "abandoned" : "lost", (string)J(r.State)["phase"]!, $"{outcome}: state phase");
                True(qb.Result("won") is null, "a second result is ignored");
                var end = J(qb.Return()!);
                Eq(("duty-result", outcome == "abandoned" ? "abandon" : "leave", "return", "quest-battle", outcome, 141), ((string)end["type"]!, (string)end["op"]!, (string)end["action"]!,
                    (string)end["kind"]!, (string)end["outcome"]!, (int)end["returnTerritory"]!), $"{outcome}: duty envelope return");
                Eq(before, Log(s), $"{outcome}: quest log byte-identical");
                True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, $"{outcome}: the prompt is offered again");
            }
        });

        Check("a_win_applies_prompt_step_then_battle_result_in_one_sequence", () =>
        {
            foreach (var (quest, qbId, npc, eobj, after) in new[] { (66086, 37, 0, 2001853, 255), (65665, 15, 1000740, 0, 5), (66005, 29, 1002647, 0, 6) })
            {
                var s = Fresh(quest);
                var (host, qb, said, _) = Make(s);
                True((bool)Enter(host, quest, qbId, npc, eobj)["accepted"]!, $"{quest} enter");
                var r = qb.Result("won")!.Value;
                True(r.Quest.Count == 2 && r.Quest.All(o => o.Accepted), $"{quest}: prompt step + battle result accepted ({string.Join(",", r.Quest.Select(o => o.Op + ":" + o.Reason))})");
                Eq(after, SeqOf(s, quest) == -1 ? 255 : SeqOf(s, quest), $"{quest} sequence after the win");
                Eq("won", (string)J(r.State)["phase"]!, "phase");
                True(J(QuestHost.ResultMessage(0, r.Quest[^1]))["entry"] is not null, "the answer carries the entry for UpdateQuest");
                if (eobj > 0) True(said.Any(l => l.Contains("INFERRED")), "object prompt on a talk step: the fallback is labelled");
            }
        });

        Check("names_candidate_spawns_the_adapted_waves_with_tc_names_and_logs_each_unbound_enemy", () =>
        {
            var s = Fresh(66086);
            var (host, qb, said, world) = Make(s, wire: "names=candidate");
            qb.WavesOf = id => QuestBattleInstanceHost.FileWaves(qbDir, id);
            True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, "enter");
            var story = world.Single().Story;
            Eq("2,4,1", string.Join(",", story.Waves.Select(w => w.Members.Count)), "waves of the project proposal (改編)");
            Eq(7, story.Enemies.Count, "seven enemies");
            True(story.Enemies.All(e => e.NameStatus.Contains("unbound")), "name status says unbound");
            Eq("布蘭伽", story.Enemies.Single(e => e.Boss).DisplayName, "boss TC name");
            Eq("INIT_POP_BOSS", story.WinParams.Single(), "win = the boss wave");
            Eq(7, said.Count(l => l.StartsWith("QB NAME UNBOUND (candidate)", StringComparison.Ordinal)), "one unbound marker per enemy");
            Eq("candidate", (string)J(qb.TakePendingEnter()!)["enemies"]!, "the front is told");
        });

        Check("seq_early_is_an_ab_token_that_passes_the_prompt_at_entry", () =>
        {
            var s = Fresh(65665);
            var (host, qb, _, _) = Make(s, wire: "noenemies,seq=early");
            var r = Enter(host, 65665, 15, 1000740);
            True((bool)r["accepted"]! && r["entry"] is not null, "accepted with the prompt step's entry");
            Eq(4, SeqOf(s, 65665), "seq=early: on the battle step during the battle");
            var won = qb.Result("won")!.Value;
            Eq(1, won.Quest.Count, "only the battle result is left");
            Eq(5, SeqOf(s, 65665), "after the win");
        });

        Check("program_wiring_is_behind_the_instance_mode", () =>
        {
            var program = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/Program.cs"));
            True(program.Contains("if (StationSwitches.BattleMode == StationTrial.BattleInstance) qbInstance = QuestBattleInstanceAttach(project);"), "host only in instance mode");
            True(program.Contains("if (qbInstance?.TakePendingEnter() is { } qbEnter)"), "zone-in request after the quest-result");
            True(program.Contains("if (qbInstance is not null) QuestBattleInstanceTick();"), "tick only with the host");
            True(program.Contains("case \"quest-battle-op\" when qbInstance is not null:"), "front op only with the host");
            var station = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/StationTrial.cs"));
            True(station.Contains("if (mode == BattleInstance)"), "BattleEnter delegates in instance mode only");
        });

        Console.WriteLine($"QB INSTANCE CHECKS {total - failed}/{total}");
        return (total - failed, total);
    }
}
