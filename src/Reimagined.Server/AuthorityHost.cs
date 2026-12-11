using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

namespace Reimagined.Server;

internal sealed class Participant(string ownerId, string characterId, bool isAi, CharacterView profile)
{
    internal string OwnerId { get; } = ownerId;
    internal string CharacterId { get; } = characterId;
    internal bool IsAi { get; } = isAi;
    internal CharacterView Profile { get; set; } = profile;
    internal long LastMoveTick { get; set; }
}

internal sealed class Party(string id, CombatWorld world, EncounterSet route)
{
    internal string Id { get; } = id;
    internal CombatWorld World { get; } = world;
    internal EncounterSet Route { get; } = route;
    internal ILookup<string, DropRule> Drops { get; } = (route.Adventure?.Drops ?? []).ToLookup(drop => drop.EnemyId, StringComparer.Ordinal);
    internal Dictionary<string, Participant> Members { get; } = [];
    internal HashSet<string> ProcessedEnemies { get; } = [];
    internal int Stage { get; set; }
    internal long LastEventSequence { get; set; }
    internal long NextStageTick { get; set; }
    internal bool Finished { get; set; }
    internal bool StageRewardsCommitted { get; set; }
    internal HashSet<string> CompletedBosses { get; } = [];
    internal Dictionary<string, (string PayloadHash, CombatCommandResult Result)> ManualReceipts { get; } = [];
}

internal sealed class AuthorityHost : BackgroundService
{
    // Serialises world ticks and requests. Requests wait asynchronously so a busy tick never parks pool threads;
    // the tick thread waits synchronously. No disk I/O happens while it is held (the save writer persists afterwards).
    private readonly SemaphoreSlim gate = new(1, 1);
    private readonly RunService runs;
    private readonly SkillCatalog catalog;
    private readonly Dictionary<string, Party> parties = [];
    private readonly Dictionary<string, string> characterParties = [];
    private readonly Dictionary<string,long> townJumps = [];
    private readonly Dictionary<string,string> lastJumpRequests = [];
    private readonly Dictionary<string, string> streamLeases = [];
    private readonly ILogger<AuthorityHost> logger;
    private long serverTick;
    private readonly EncounterSettings encounters;
    private readonly Campaign campaign;
    private readonly FieldTravel travel;
    private readonly IReadOnlyDictionary<string, EquipmentDefinition> equipment;
    private readonly TerritoryCatalog territories;
    private readonly TownPresence town;
    private readonly FieldWorlds fields;
    private readonly StoryQuestHost story;
    internal StoryQuestHost Story => story;

    /// <summary>Class/job quest practice from the human's own effective hits or heals in the field world (same rule as instanced runs).</summary>
    private void FieldPractice(string owner, string characterId, string runId, string cast) =>
        runs.RecordPracticeHit(owner, characterId, runId, cast, "field");
    private readonly Dictionary<string, string> combatGeometryProblems = new(StringComparer.Ordinal);

    public AuthorityHost(RunService runs, SkillCatalog catalog, ILogger<AuthorityHost> logger, EncounterSettings settings, Campaign campaign, FieldTravel travel,
        TerritoryCatalog territories)
    {
        this.runs = runs;
        this.catalog = catalog;
        this.logger = logger;
        encounters = settings;
        this.campaign = campaign;
        this.travel = travel;
        equipment = settings.Equipment;
        this.territories = territories;
        fields = new FieldWorlds(territories, runs, catalog, travel, settings.Equipment, settings.FieldRoutes);
        town = new TownPresence(territories, runs, travel, fields);
        story = new StoryQuestHost(territories.ProjectRoot, territories, fields, town, runs);
        fields.PracticeListener = FieldPractice;
        logger.LogInformation("Main scenario steps: {Quests} quests loaded in {Ms} ms", story.Book.Quests.Count, (int)story.LoadTime.TotalMilliseconds);
        foreach (var issue in territories.Issues) logger.LogWarning("Territory data: {Issue}", issue);
        foreach (var issue in fields.Issues) logger.LogWarning("Field data: {Issue}", issue);
        foreach (var route in settings.Routes.Concat(settings.JobTrials).Concat(settings.StoryRoutes).Concat(settings.FieldRoutes))
        {
            var problems = new List<string>();
            if (territories.CombatGeometry(route, problems) is null && problems.Count > 0)
            {
                combatGeometryProblems[route.Dungeon.Id] = string.Join("; ", problems);
                logger.LogError("Route {Route} keeps open geometry; placements invalid on original collision: {Problems}", route.Dungeon.Id, problems);
            }
        }
    }

    /// <summary>Routes whose configured placements did not fit the original collision (they keep their legacy geometry).</summary>
    internal IReadOnlyDictionary<string, string> CombatGeometryProblems => combatGeometryProblems;
    internal FieldWorlds Fields => fields;

    internal IReadOnlyList<Career> Characters(string ownerId) => runs.ListCharacters(ownerId);

    internal async Task<CharacterView> CreateAsync(string ownerId, CreateCharacterRequest request)
    {
        ValidateRequestId(request.RequestId);
        var job = catalog.Jobs.SingleOrDefault(candidate => candidate.Id == request.JobId);
        if (job?.StartingTownId is null || job.StarterEquipmentId is null)
            throw new RuleException("initial-job-unavailable", "Choose an available starting class.");
        var weapon = equipment[job.StarterEquipmentId];
        var id = "char-" + StableId(ownerId + "\0" + request.RequestId);
        var operation = new Operation("create-" + request.RequestId, ownerId, id);
        return await Durable(() =>
        {
            runs.CreateCharacter(operation, request.JobId, request.Name, request.Appearance.ReadAppearance());
            runs.GrantEquipment(ServerOperation(ownerId, id, "starter-equipment"), weapon.Id);
            runs.Equip(ServerOperation(ownerId, id, "starter-equip"), weapon);
            return runs.GetCharacter(ownerId, id);
        });
    }

    /// <summary>
    /// Runs <paramref name="work"/> under the gate, then, if it changed the save, waits (without holding the gate)
    /// until that change is on disk, so an acknowledged request survives a hard kill of the process.
    /// </summary>
    private async Task<T> Durable<T>(Func<T> work)
    {
        await gate.WaitAsync().ConfigureAwait(false);
        T value;
        long before, after;
        try
        {
            before = runs.Revision;
            value = work();
            after = runs.Revision;
        }
        finally { gate.Release(); }
        if (after != before) await runs.WhenDurable(after).ConfigureAwait(false);
        return value;
    }

    internal Task<ServerState> StateAsync(string ownerId, string characterId) => Durable(() => StateCore(ownerId, characterId));

    private ServerState StateCore(string ownerId, string characterId)
    {
        {
            var (profile, lastSettlement) = runs.GetCharacterWithSettlement(ownerId, characterId);
            profile = fields.DropStaleQuestBattle(profile);
            var missingRewards=runs.MissingQuestRewards(profile.Career);
            if (missingRewards.Length!=0)
                profile=runs.RestoreQuestRewards(ServerOperation(ownerId,characterId,"restore-quest-rewards-"+string.Join(",",missingRewards)));
            // Seamless field world: an active field run, or a saved position in an open-field territory with no run.
            if (!characterParties.ContainsKey(characterId) && !travel.Present(characterId) && fields.ShouldBePresent(profile))
            {
                try
                {
                    if (!fields.Present(characterId)) fields.Resume(profile, serverTick);
                    profile = runs.GetCharacter(ownerId, characterId);
                    town.Leave(characterId);
                    return new ServerState(profile, "field", null, fields.Combat(characterId), fields.Members(characterId), lastSettlement, serverTick,
                        MainScenario: campaign.Status(profile.Career), World: PopWorld(profile.Career, fields.View(profile.Career, serverTick)), Quests: story.View(profile), JobQuests: runs.JobQuestState(profile.Career));
                }
                catch (RuleException error)
                {
                    logger.LogWarning("Field world could not resume {Character}: {Reason}", characterId, error.Message);
                }
            }
            if (profile.Run is not null && !characterParties.ContainsKey(characterId) && profile.Run.Phase == RunPhase.Active &&
                profile.Run.Mode != RunMode.Field)
                profile = RecoverParty(ownerId, profile);
            if (characterParties.TryGetValue(characterId, out var partyId) && parties.TryGetValue(partyId, out var party))
            {
                var members = party.Members.Values.Select(member => new MemberView(member.CharacterId,
                    member.Profile.Career.DisplayName,member.IsAi,member.Profile.Run?.JobId ?? member.Profile.Career.SelectedJobId,
                    member.Profile.Career.Equipment,member.Profile.Career.WornAppearances,member.Profile.Career.Appearance)).ToList();
                town.Leave(characterId);
                return new ServerState(profile, profile.Run is null ? "town" : "dungeon", party.Id,
                    party.World.Snapshot(), members, lastSettlement, serverTick, MainScenario: campaign.Status(profile.Career), Quests: story.View(profile), JobQuests: runs.JobQuestState(profile.Career));
            }
            var field = profile.Run == null ? travel.View(profile.Career,serverTick) : null;
            // Town presence exists only while the character is in town; any other location removes it (position kept).
            var territory = profile.Run == null && field == null && !travel.Present(characterId) ? town.View(profile.Career, serverTick) : null;
            if (territory is not null) territory = territory with { Npcs = story.Pop(profile.Career, territory.Npcs) };
            if (territory == null) town.Leave(characterId);
            JumpSnapshot? townJump=null;
            if(townJumps.TryGetValue(characterId,out var started))
            {
                if(profile.Run==null && field==null) townJump=FootJump.At(started,serverTick);
                if(townJump==null) townJumps.Remove(characterId);
            }
            return new ServerState(profile, profile.Run is null ? field is null ? "town" : "field" : "dungeon", null, null, [],
                lastSettlement, serverTick, MainScenario: campaign.Status(profile.Career),Field:field,TownJump:townJump,Territory:territory,
                Quests: story.View(profile), JobQuests: runs.JobQuestState(profile.Career));
        }
    }

    /// <summary>Nearby NPC placements with the npc-pop-v1 visibility for this character's quest state.</summary>
    private FieldWorldView? PopWorld(Career career, FieldWorldView? world) => world is null ? null : world with { Npcs = story.Pop(career, world.Npcs) };

    internal Task<CommandReply> CommandAsync(string ownerId, ClientCommand command)
    {
        ValidateRequestId(command.RequestId);
        if (string.IsNullOrWhiteSpace(command.CharacterId)) throw new RuleException("missing-character", "Select a character.");
        return Durable(() => CommandCore(ownerId, command));
    }

    private CommandReply CommandCore(string ownerId, ClientCommand command)
    {
        {
            runs.GetCharacter(ownerId, command.CharacterId);
            // Any command may start a run or field visit (which refuses town saves): keep the walked position first.
            if (command.Kind != "town-move") town.Persist(command.CharacterId);
            var operation = new Operation(command.RequestId, ownerId, command.CharacterId);
            var args = command.Args.ValueKind == JsonValueKind.Undefined ? JsonSerializer.SerializeToElement(new { }) : command.Args;
            if (args.ValueKind != JsonValueKind.Object) throw new RuleException("invalid-arguments", "Command arguments must be an object.");
            object? result = null;
            int? leftField = null;
            // Main scenario step runtime (state.quests): story-accept / story-interact / story-turn-in / story-reward / story-dialogue.
            if (story.Command(operation, command.Kind, args, out var storyResult))
                return new CommandReply(true, "accepted", StateCore(ownerId, command.CharacterId), storyResult);
            if (fields.Present(command.CharacterId))
            {
                var fieldCareer = runs.GetCharacter(ownerId, command.CharacterId).Career;
                if (fields.Command(fieldCareer, operation, command.Kind, args, serverTick, out var fieldResult))
                    return new CommandReply(true, "accepted", StateCore(ownerId, command.CharacterId), fieldResult);
                if (command.Kind is "enter" or "field-horde" or "field-horde-teleport" or "party-join" or "job-select" or "job-unlock" or "job-study-select")
                {
                    // Instances and job changes end the field visit (the position is kept: returning resumes the field there).
                    if (fields.InCombat(command.CharacterId)) throw new RuleException("in-combat", "請先結束野外戰鬥。");
                    leftField = fields.TerritoryOf(command.CharacterId);
                    fields.Leave(command.CharacterId, command.Kind, serverTick);
                }
            }
            if(command.Kind.StartsWith("field-",StringComparison.Ordinal) && command.Kind is not ("field-hunt" or "field-horde" or "field-horde-teleport" or "field-auto" or "field-engage" or "field-attune"))
            {
                travel.Command(runs.GetCharacter(ownerId,command.CharacterId).Career,command.Kind,args,serverTick);
                return new CommandReply(true,"accepted",StateCore(ownerId,command.CharacterId));
            }
            switch (command.Kind)
            {
                case "territory-enter":
                {
                    // Enter an open-field territory without walking to its town exit (same arrival PopRange). Not from an instance.
                    var career = runs.GetCharacter(ownerId, command.CharacterId).Career;
                    if (characterParties.ContainsKey(command.CharacterId) || career.ActiveRunId is not null || travel.Present(command.CharacterId))
                        throw new RuleException("field-unavailable", "請先返回城鎮。");
                    town.Leave(command.CharacterId);
                    fields.EnterAtArrival(career, (int)args.Number("territoryId", 140), serverTick, args.OptionalString("buildId"));
                    break;
                }
                case "auto-pick":
                    // Automatic skill choices (default on). State: profile.career.autoPickEnabled.
                    result = runs.SetAutoPickChoices(operation, args.Boolean("enabled", true));
                    break;
                case "resolve-choices":
                    // The client's countdown ended: the recommended build takes the pending choice(s).
                    result = runs.ResolvePendingChoices(operation, args.Boolean("includeNewest", true));
                    Sync(command.CharacterId, (CharacterView)result);
                    break;
                case "territory-companions":
                    result = runs.SetFieldCompanions(operation, args.Boolean("enabled", true));
                    break;
                case "territory-ready":
                case "client-ready":
                {
                    // The client finished loading the town territory (the field world handles its own ready above).
                    if (!town.Ready(runs.GetCharacter(ownerId, command.CharacterId).Career, serverTick))
                        return new CommandReply(false, "not-in-town-territory", StateCore(ownerId, command.CharacterId));
                    break;
                }
                case "town-aethernet":
                {
                    // Town fast travel at the original aethernet (plaza crystal and shards; TownPresence.Aethernet).
                    var career = runs.GetCharacter(ownerId, command.CharacterId).Career;
                    if (characterParties.ContainsKey(command.CharacterId))
                        return new CommandReply(false, "not-in-town-territory", StateCore(ownerId, command.CharacterId));
                    town.Aethernet(career, (int)args.Number("aetheryteId"), serverTick);
                    break;
                }
                // Territory travel (TerritoryTravel.cs; docs/server-v31.md "Territory travel"): teleport, original warps, command travel.
                case "teleport":
                    result = town.Travel.Teleport(operation, (int)args.Number("aetheryteId"), serverTick, characterParties.ContainsKey(command.CharacterId));
                    break;
                case "warp":
                    result = town.Travel.Warp(operation, (long)args.Number("sourceId"), (int)args.Number("warpRow"), serverTick, characterParties.ContainsKey(command.CharacterId));
                    break;
                case "territory-go":
                    result = town.Travel.Go(operation, (int)args.Number("territoryId"), serverTick, characterParties.ContainsKey(command.CharacterId));
                    break;
                case "town-move":
                {
                    // Server-authoritative town walking (Territory location). Not gated on anything else the client does in town.
                    var career = runs.GetCharacter(ownerId, command.CharacterId).Career;
                    if (characterParties.ContainsKey(command.CharacterId) ||
                        !town.Move(career, args.Number("x"), args.Number("z"), serverTick))
                        return new CommandReply(false, "not-in-town-territory", StateCore(ownerId, command.CharacterId));
                    break;
                }
                case "field-attune":
                {
                    var currentId=args.OptionalId("currentId")??0;
                    // Seamless field: the authoritative field-world position, not the legacy hunt position.
                    if(fields.Present(command.CharacterId)) fields.RequireGroundCurrent(command.CharacterId,currentId);
                    else travel.RequireGroundCurrent(runs.GetCharacter(ownerId,command.CharacterId).Career,currentId);
                    result=runs.AttuneFieldCurrent(operation,currentId);
                    break;
                }
                case "field-horde-teleport":
                {
                    if(args.EnumerateObject().Any(p=>p.Name!="buildId"))
                        throw new RuleException("field-unavailable","請選擇目前城鎮的以太之光目的地。");
                    var build=args.RequiredString("buildId");
                    if(runs.HasEnteredHorde(operation,build)) break;
                    var career=runs.GetCharacter(ownerId,command.CharacterId).Career;
                    if(career.ActiveRunId!=null || travel.Present(command.CharacterId))
                        throw new RuleException("field-unavailable","請先返回城鎮再使用以太之光。");
                    var destination=travel.Zones.Values.Single(z=>z.CityId==career.OriginTownId);
                    if(destination.HordeRouteId==null) throw new RuleException("field-unavailable","這座城鎮沒有可傳送的怪潮。");
                    result=Enter(ownerId,command.CharacterId,operation,build,destination.HordeRouteId);
                    break;
                }
                case "field-horde":
                {
                    if(args.EnumerateObject().Any(p=>p.Name!="buildId"))
                        throw new RuleException("field-unavailable","怪潮只能從角色所在的野外發起。");
                    var build=args.RequiredString("buildId");
                    if(runs.HasEnteredHorde(operation,build)) break;
                    if(leftField is { } fieldTerritory)
                    {
                        // From the seamless field: the territory's horde, instanced; settling returns to the field position.
                        var hordeRoute=travel.Zones.TryGetValue(fieldTerritory,out var zone) && zone.HordeRouteId is { } r ? r
                            : throw new RuleException("field-unavailable","這個野外沒有怪潮。");
                        result=Enter(ownerId,command.CharacterId,operation,build,hordeRoute);
                        break;
                    }
                    var horde=travel.Horde(command.CharacterId);
                    result=Enter(ownerId,command.CharacterId,operation,build,horde);
                    travel.StartHorde(command.CharacterId);
                    break;
                }
                case "field-auto":
                    if(!travel.Present(command.CharacterId) || characterParties.ContainsKey(command.CharacterId))
                        throw new RuleException("field-unavailable","請先返回野外。");
                    result=runs.SetAutoBattle(operation,args.Boolean("enabled",true));
                    break;
                case "field-engage":
                {
                    var career=runs.GetCharacter(ownerId,command.CharacterId).Career;
                    if(!career.AutoBattle) throw new RuleException("auto-battle-off","自動戰鬥已關閉。");
                    var index=travel.RequireContact(command.CharacterId,serverTick);
                    var horde=index==FieldTravel.HordeContact;
                    var route=horde?travel.Horde(command.CharacterId):travel.Hunt(command.CharacterId,index,serverTick);
                    result=Enter(ownerId,command.CharacterId,operation,args.RequiredString("buildId"),route);
                    if(horde) travel.StartHorde(command.CharacterId);
                    else travel.StartHunt(command.CharacterId,index,serverTick);
                    break;
                }
                case "field-hunt":
                {
                    var index=args.TryGetProperty("index",out var spot) && spot.TryGetInt32(out var number)?number:-1;
                    var route=travel.Hunt(command.CharacterId,index,serverTick);
                    result=Enter(ownerId,command.CharacterId,operation,args.RequiredString("buildId"),route);
                    travel.StartHunt(command.CharacterId,index,serverTick);
                    break;
                }
                case "enter":
                    if(travel.Present(command.CharacterId) || encounters.Get(args.OptionalString("routeId")).SceneKey is "field-hunt" or "field-horde")
                        throw new RuleException("field-unavailable","請由野外目標開始交戰，或先返回城鎮。");
                    result = Enter(ownerId, command.CharacterId, operation, args.RequiredString("buildId"), args.OptionalString("routeId"));
                    break;
                case "party-join":
                    result = Join(ownerId, command.CharacterId, operation, args.RequiredString("partyId"), args.RequiredString("buildId"));
                    break;
                case "select":
                    result = runs.SelectAbility(operation, args.RequiredString("offerId"), args.RequiredString("abilityId"), args.OptionalString("replacementAbilityId"));
                    Sync(command.CharacterId, (CharacterView)result);
                    break;
                case "intermission":
                    result = runs.ChooseIntermission(operation,args.RequiredString("choiceId"),args.RequiredString("option"));
                    Sync(command.CharacterId,(CharacterView)result);
                    break;
                case "reroll":
                    result = runs.Reroll(operation, args.RequiredString("offerId"));
                    Sync(command.CharacterId, (CharacterView)result);
                    break;
                case "exclude":
                    result = runs.ExcludeAbility(operation, args.RequiredString("offerId"), args.RequiredString("abilityId"));
                    Sync(command.CharacterId, (CharacterView)result);
                    break;
                case "move":
                {
                    var party = OwnedParty(command.CharacterId);
                    party.World.SetMoveInput(command.CharacterId, Math.Clamp(args.Number("x"), -1, 1), Math.Clamp(args.Number("z"), -1, 1));
                    party.Members[command.CharacterId].LastMoveTick = party.World.Tick;
                    break;
                }
                case "jump":
                {
                    if(lastJumpRequests.GetValueOrDefault(command.CharacterId)==command.RequestId) break;
                    if(characterParties.TryGetValue(command.CharacterId,out var partyId))
                    {
                        var party=parties[partyId];
                        if(party.Finished) throw new RuleException("party-finished","這場戰鬥已結束。");
                        var jump=party.World.Jump(command.CharacterId);
                        if(!jump.Accepted) return new(false,jump.Reason,StateCore(ownerId,command.CharacterId),jump);
                    }
                    else if(travel.Present(command.CharacterId))
                    {
                        try { travel.Jump(runs.GetCharacter(ownerId,command.CharacterId).Career,serverTick,args.Boolean("automaticTakeoff",false)); }
                        catch(RuleException error) when(error.Code is "already-airborne" or "field-unavailable")
                        { return new(false,error.Code,StateCore(ownerId,command.CharacterId)); }
                    }
                    else
                    {
                        var career=runs.GetCharacter(ownerId,command.CharacterId).Career;
                        if(career.ActiveRunId!=null) throw new RuleException("jump-unavailable","目前無法跳躍。");
                        if(townJumps.TryGetValue(command.CharacterId,out var start) && FootJump.Airborne(start,serverTick))
                            return new(false,"already-airborne",StateCore(ownerId,command.CharacterId));
                        townJumps[command.CharacterId]=serverTick;
                    }
                    lastJumpRequests[command.CharacterId]=command.RequestId;
                    break;
                }
                case "autocast":
                    var battleWorld=OwnedParty(command.CharacterId).World;
                    result=runs.SetAutoBattle(operation,args.Boolean("enabled",true));
                    battleWorld.SetAutoCast(command.CharacterId,runs.GetCharacter(ownerId,command.CharacterId).Career.AutoBattle);
                    break;
                case "target":
                {
                    var response = OwnedParty(command.CharacterId).World.SetTarget(command.CharacterId, args.OptionalString("targetId"));
                    if (!response.Accepted) return new CommandReply(false, response.Reason, StateCore(ownerId, command.CharacterId), response);
                    result = response;
                    break;
                }
                case "burst":
                {
                    var policy = args.RequiredString("policy");
                    policy = policy switch { "on-cooldown" => "cooldown", "situational" => "contextual", _ => policy };
                    if (policy is not ("cooldown" or "contextual" or "manual")) throw new RuleException("invalid-burst-policy", policy);
                    OwnedParty(command.CharacterId).World.SetBurstPolicy(command.CharacterId, policy);
                    break;
                }
                case "ability":
                {
                    CombatPoint? destination = args.TryGetProperty("x", out _) && args.TryGetProperty("z", out _)
                        ? new CombatPoint(args.Number("x"), args.Number("z")) : null;
                    var party = OwnedParty(command.CharacterId);
                    var key = command.CharacterId + "\0" + command.RequestId;
                    var payloadHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(command, Program.JsonOptions))));
                    CombatCommandResult response;
                    if (party.ManualReceipts.TryGetValue(key, out var receipt))
                    {
                        if (receipt.PayloadHash != payloadHash) throw new RuleException("operation-conflict", "Manual action request ID was reused with another payload.");
                        response = receipt.Result;
                    }
                    else
                    {
                        response = party.World.RequestAbility(command.CharacterId, args.RequiredString("abilityId"), args.OptionalString("targetId"), destination);
                        party.ManualReceipts.Add(key, (payloadHash, response));
                    }
                    if (!response.Accepted) return new CommandReply(false, response.Reason, StateCore(ownerId, command.CharacterId), response);
                    result = response;
                    break;
                }
                case "limit-break":
                case "auto-limit-break":
                {
                    // Party limit break (Combat/LimitBreak.cs): limit-break {abilityId, targetId?}; auto-limit-break {enabled}
                    // stores the career setting (default on) and applies it to the active run and the live combat actor.
                    if (command.Kind == "auto-limit-break")
                    {
                        var enabled = args.Boolean("enabled", true);
                        result = runs.SetAutoLimitBreak(operation, enabled);
                        if (fields.Present(command.CharacterId)) fields.SetAutoLimitBreak(command.CharacterId, enabled);
                        else if (characterParties.TryGetValue(command.CharacterId, out var lbPartyId) && parties.TryGetValue(lbPartyId, out var lbOwned))
                            lbOwned.World.SetAutoLimitBreak(command.CharacterId, enabled);
                        break;
                    }
                    CombatCommandResult limit;
                    if (!fields.Present(command.CharacterId) && !characterParties.ContainsKey(command.CharacterId))
                        return new CommandReply(false, "limit-break-not-in-combat", StateCore(ownerId, command.CharacterId));
                    if (fields.Present(command.CharacterId))
                        limit = fields.LimitBreak(command.CharacterId, args.RequiredString("abilityId"), args.OptionalString("targetId"), serverTick);
                    else
                    {
                        var party = OwnedParty(command.CharacterId);
                        var key = command.CharacterId + "\0" + command.RequestId;
                        var payloadHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(JsonSerializer.Serialize(command, Program.JsonOptions))));
                        if (party.ManualReceipts.TryGetValue(key, out var receipt))
                        {
                            if (receipt.PayloadHash != payloadHash) throw new RuleException("operation-conflict", "Manual action request ID was reused with another payload.");
                            limit = receipt.Result;
                        }
                        else
                        {
                            limit = party.World.RequestLimitBreak(command.CharacterId, args.RequiredString("abilityId"), args.OptionalString("targetId"));
                            party.ManualReceipts.Add(key, (payloadHash, limit));
                        }
                    }
                    if (!limit.Accepted) return new CommandReply(false, limit.Reason, StateCore(ownerId, command.CharacterId), limit);
                    result = limit;
                    break;
                }
                case "settle":
                {
                    var profile = runs.GetCharacter(ownerId, command.CharacterId);
                    var runId = args.OptionalString("runId") ?? profile.Run?.Id
                        ?? runs.LastSettlement(ownerId, command.CharacterId)?.RunId
                        ?? throw new RuleException("no-run-to-settle", "No completed run.");
                    result = runs.SettleRun(operation, runId);
                    DetachSettledCharacter(command.CharacterId, ((Settlement)result).RunId);
                    if(profile.Run?.Id==runId)
                    {
                        travel.FinishHunt(command.CharacterId);
                        var settledCareer=runs.GetCharacter(ownerId,command.CharacterId).Career;
                        if(profile.Run.DungeonId.StartsWith("field-horde.",StringComparison.Ordinal) &&
                           !(settledCareer.TownLocation is { } at && fields.IsField(at.TerritoryId)))
                            travel.ReturnFromHorde(settledCareer,profile.Run.DungeonId);
                    }
                    break;
                }
                case "job-unlock":
                {
                    var jobId = args.RequiredString("jobId");
                    if (catalog.JobQuests.Any(q=>q.Kind=="promotion" && q.TargetJobId==jobId))
                        throw new RuleException("job-quest-required","Complete the trainer's job quest.");
                    result = runs.UnlockJob(operation, jobId);
                    break;
                }
                case "job-select": result = runs.SelectJob(operation, args.RequiredString("jobId")); break;
                case "job-study-select": result = runs.SelectStudy(operation,args.RequiredString("jobId")); break;
                case "job-quest-step":
                    result=runs.AdvanceJobQuest(operation,args.OptionalId("questId") ?? throw new RuleException("missing-argument","questId"),
                        args.RequiredString("stepId"),args.OptionalId("objectId") ?? throw new RuleException("missing-argument","objectId"));
                    break;
                case "job-quest-interact":
                    // No-chore rule: one interaction at the NPC turns in what is ready and accepts (and, if possible, finishes) what it issues.
                    result=runs.InteractJobQuest(operation,args.OptionalId("npcId") ?? throw new RuleException("missing-argument","npcId"),args.OptionalId("questId"));
                    break;
                case "job-quest-accept":
                case "job-quest-turn-in":
                {
                    var questId=args.OptionalId("questId") ?? throw new RuleException("missing-argument","questId");
                    var npcId=args.OptionalId("npcId") ?? throw new RuleException("missing-argument","npcId");
                    result=command.Kind=="job-quest-accept" ? runs.AcceptJobQuest(operation,questId,npcId) : runs.FinishJobQuest(operation,questId,npcId);
                    break;
                }
                case "msq-accept":
                case "msq-complete":
                    result = runs.UpdateStoryQuest(operation,campaign,args.OptionalId("questId") ??
                        throw new RuleException("msq-invalid-id","請選擇有效的主線任務。"),
                        args.OptionalId("npcId"),command.Kind == "msq-accept");
                    break;
                case "quest-reward-choose":
                    result=runs.ClaimQuestOption(operation,args.OptionalId("questId") ?? throw new RuleException("missing-quest","questId"),args.RequiredString("itemId"));
                    break;
                case "wardrobe":
                    result=runs.ApplyAppearance(operation,args.RequiredString("slot"),args.OptionalString("itemId"));
                    break;
                case "equip":
                {
                    var itemId = args.RequiredString("itemId");
                    if (!equipment.TryGetValue(itemId, out var item) || args.RequiredString("slot") != item.Slot)
                        throw new RuleException("equipment-slot-mismatch", itemId);
                    result = runs.Equip(operation, item);
                    break;
                }
                case "quest-accept":
                case "quest-turn-in":
                {
                    var questId = args.RequiredString("questId");
                    if (!encounters.Quests.TryGetValue(questId, out var quest)) throw new RuleException("quest-unavailable", questId);
                    result = command.Kind == "quest-accept" ? runs.AcceptFieldQuest(operation, quest) : runs.CompleteFieldQuest(operation, quest);
                    break;
                }
                case "appearance":
                {
                    var appearance = args.GetProperty("appearance").ReadAppearance()
                        ?? throw new RuleException("invalid-appearance", "Appearance is required.");
                    var updated = runs.SetAppearance(operation, args.RequiredString("name"), appearance);
                    result = updated;
                    break;
                }
                default: throw new RuleException("unknown-command", command.Kind);
            }
            if (fields.Present(command.CharacterId))
            {
                if (command.Kind is "select" or "reroll" or "exclude" or "intermission" or "resolve-choices") fields.Sync(command.CharacterId);
                else if (command.Kind is "equip" or "wardrobe" or "appearance") fields.Refresh(command.CharacterId);
            }
            return new CommandReply(true, "accepted", StateCore(ownerId, command.CharacterId), result);
        }
    }

    internal async Task<string> AcquireStreamAsync(string ownerId, string characterId)
    {
        await gate.WaitAsync().ConfigureAwait(false);
        try
        {
            runs.GetCharacter(ownerId, characterId);
            var lease = Guid.NewGuid().ToString("N");
            streamLeases[characterId] = lease;
            return lease;
        }
        finally { gate.Release(); }
    }

    internal async Task ReleaseStreamAsync(string characterId, string lease)
    {
        await gate.WaitAsync().ConfigureAwait(false);
        try
        {
            if (streamLeases.GetValueOrDefault(characterId) != lease) return;
            streamLeases.Remove(characterId);
            travel.Leave(characterId);
            town.Leave(characterId);
            if (characterParties.TryGetValue(characterId, out var partyId) && parties.TryGetValue(partyId, out var party))
                party.World.SetMoveInput(characterId, 0, 0);
        }
        finally { gate.Release(); }
    }

    public override async Task StopAsync(CancellationToken cancellationToken)
    {
        await base.StopAsync(cancellationToken).ConfigureAwait(false);
        await gate.WaitAsync(CancellationToken.None).ConfigureAwait(false);
        try { town.PersistAll(); fields.PersistAll(serverTick); }
        finally { gate.Release(); }
    }

    protected override Task ExecuteAsync(CancellationToken stoppingToken)
    {
        // A dedicated thread: the 60 Hz loop never depends on thread-pool availability.
        var finished = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var thread = new Thread(() =>
        {
            try { TickLoop(stoppingToken); finished.TrySetResult(); }
            catch (Exception error) { finished.TrySetException(error); }
        }) { IsBackground = true, Name = "authority-tick", Priority = ThreadPriority.AboveNormal };
        thread.Start();
        return finished.Task;
    }

    private void TickLoop(CancellationToken stoppingToken)
    {
        using var clock = new TickClock();
        var diagnostics = new TickDiagnostics(logger);
        var period = Stopwatch.Frequency / (double)TickRate;
        var origin = Stopwatch.GetTimestamp();
        long index = 0;
        while (!stoppingToken.IsCancellationRequested)
        {
            index++;
            // Due times are anchored to the start so the rate stays exactly 60/s without drift.
            var due = origin + (long)Math.Round(index * period);
            clock.SleepUntil(due);
            var woke = Stopwatch.GetTimestamp();
            var late = woke - due;
            if (late > MaximumCatchUp * period)
            {
                // After a long stall do not burst the missed ticks under the gate; resume the schedule from now.
                diagnostics.Stall(late);
                origin = woke - (long)Math.Round(index * period);
            }
            gate.Wait(CancellationToken.None);
            var entered = Stopwatch.GetTimestamp();
            // E14: per-section split so a long tick names its owner (travel+town / parties / fields / story).
            long tTown = entered, tParties = entered, tFields;
            try
            {
                serverTick++;
                travel.Tick(serverTick);
                town.Tick(serverTick);
                tTown = Stopwatch.GetTimestamp();
                foreach (var party in parties.Values) TickParty(party);
                tParties = Stopwatch.GetTimestamp();
            }
            catch (Exception error)
            {
                logger.LogError(error, "Authoritative party tick failed; persisted rewards remain idempotent.");
            }
            try { fields.Tick(serverTick); }
            catch (Exception error)
            {
                logger.LogError(error, "Field world tick failed; persisted rewards remain idempotent.");
            }
            tFields = Stopwatch.GetTimestamp();
            try { story.Tick(serverTick); }
            catch (Exception error)
            {
                logger.LogError(error, "Story arrival check failed; quest progress is idempotent.");
            }
            finally { gate.Release(); }
            var done = Stopwatch.GetTimestamp();
            var partiesEnd = Math.Max(tParties, tTown);
            diagnostics.Record(woke, late, entered - woke, done - entered,
                tTown - entered, partiesEnd - tTown, tFields - partiesEnd, done - tFields);
        }
    }

    internal const int TickRate = 60;
    private const int MaximumCatchUp = 6;

    private CharacterView Enter(string owner, string characterId, Operation operation, string buildId, string? routeId)
    {
        var route = encounters.Get(routeId);
        if (route.SceneKey == "story-trial")
            RequireStoryBattleAccess(runs.GetCharacter(owner,characterId).Career, route);
        var quest = catalog.JobQuests.FirstOrDefault(q => q.RequiredRouteId==route.Dungeon.Id);
        if (quest!=null)
        {
            var current=runs.GetCharacter(owner,characterId);
            if (current.Career.SelectedJobId!=quest.BaseJobId ||
                current.Career.JobQuests.GetValueOrDefault(quest.QuestId) is not {Status:"active"} progress ||
                progress.StepIndex<(quest.ObjectiveSteps?.Count ?? 0))
                throw new RuleException("job-trial-unavailable","Accept this class's trial before entering.");
        }
        runs.EnterRun(operation, route.Dungeon, buildId, StableSeed(operation.OwnerId + "\0" + operation.Id),
            quest==null ? RunMode.Roguelike:RunMode.FixedChallenge,quest==null ? null:catalog.Build(buildId).StartingAbilityIds);
        var profile = runs.GetCharacter(owner, characterId);
        if (profile.Run is { Phase: RunPhase.Active } && !characterParties.ContainsKey(characterId))
            StartParty(owner, profile);
        return profile;
    }

    private CharacterView Join(string owner, string characterId, Operation operation, string partyId, string buildId)
    {
        if (characterParties.GetValueOrDefault(characterId) == partyId) return runs.GetCharacter(owner, characterId);
        if (!parties.TryGetValue(partyId, out var party) || party.Finished) throw new RuleException("party-unavailable", partyId);
        if (party.Route.SceneKey=="job-trial") throw new RuleException("solo-job-trial","This duty is a personal trial.");
        if(party.Route.SceneKey=="field-horde" && travel.Horde(characterId)!=party.Route.Dungeon.Id)
            throw new RuleException("field-unavailable","請到隊伍所在的野外加入怪潮。");
        var joining = runs.GetCharacter(owner, characterId);
        if (party.Route.SceneKey == "story-trial")
            RequireStoryBattleAccess(joining.Career, party.Route);
        var joiningRole = catalog.Job(joining.Career.SelectedJobId).PartyRole;
        var companion = party.Members.Values.Where(member => member.IsAi)
            .OrderByDescending(member => catalog.Job(member.Profile.Career.SelectedJobId).PartyRole == joiningRole).FirstOrDefault();
        if (party.Members.Count >= 8 && companion is null) throw new RuleException("party-full", partyId);
        if (characterParties.ContainsKey(characterId)) throw new RuleException("character-already-in-party", characterId);
        runs.EnterRun(operation, party.Route.Dungeon, buildId, StableSeed(operation.OwnerId + "\0" + operation.Id));
        var profile = runs.GetCharacter(owner, characterId);
        if (profile.Run is null) return profile;
        if (companion is not null)
        {
            var companionRun = companion.Profile.Run!;
            runs.FailRun(ServerOperation(companion.OwnerId, companion.CharacterId, "replace-" + companionRun.Id));
            runs.SettleRun(ServerOperation(companion.OwnerId, companion.CharacterId, "settle-" + companionRun.Id), companionRun.Id);
            party.World.RemoveActor(companion.CharacterId);
            party.Members.Remove(companion.CharacterId);
            characterParties.Remove(companion.CharacterId);
        }
        AddParticipant(party, owner, profile, false);
        characterParties[characterId] = party.Id;
        if(party.Route.SceneKey=="field-horde") travel.StartHorde(characterId);
        foreach (var bossId in party.CompletedBosses)
            runs.RecordBossDefeat(ServerOperation(owner, characterId, "joined-checkpoint-" + profile.Run.Id + "-" + bossId), bossId);
        party.Members[characterId].Profile = runs.GetCharacter(owner, characterId);
        return profile;
    }

    private void AddParticipant(Party party, string owner, CharacterView profile, bool ai, (int Power, bool Ready)? mirrorWeapon = null)
    {
        var run = profile.Run ?? throw new InvalidOperationException("A party actor requires an active run.");
        var characterId = profile.Career.CharacterId;
        var spawns = party.Route.ActorSpawns;
        var position = spawns[party.World.NextPartySlot % spawns.Count];
        var worn = profile.Career.Equipment.Where(slot => equipment.TryGetValue(slot.Value, out var item) &&
            item.Slot == slot.Key && item.RequiredLevel <= run.PermanentLevelAtEntry && profile.Career.OwnedEquipment.Contains(item.Id) &&
            (item.Slot=="weapon" || item.AllowedJobs==null || item.AllowedJobs.Contains(run.JobId))).Select(slot=>equipment[slot.Value]).ToArray();
        var mainHand=worn.FirstOrDefault(item=>item.Slot=="weapon");
        var jobWeaponReady=mainHand?.SupportsJob(run.JobId)==true;
        var weaponPower=jobWeaponReady ? mainHand!.WeaponPower : 0;
        // "mirror-leader" (AI companions): the leader's weapon multiplier, no companion gear to manage.
        if(mirrorWeapon is { } mirror) (weaponPower,jobWeaponReady)=mirror;
        party.World.AddActor(characterId,run,position,ai,worn.Sum(item=>item.BonusHealth),
            weaponPower,
            worn.Sum(item=>item.PhysicalDefense),worn.Sum(item=>item.MagicalDefense),jobWeaponReady);
        party.Members.Add(characterId, new Participant(owner, characterId, ai, profile));
        if(!ai) party.World.SetAutoCast(characterId,profile.Career.AutoBattle);
    }

    private void AddCompanions(Party party, string owner, RunState leaderRun)
    {
        var aiOwner = "companions-" + owner;
        var missingRoles = new List<string> { "tank", "healer", "damage", "damage" };
        if (party.Route.CompanionPartySize==8) missingRoles.AddRange(["tank","healer","damage","damage"]);
        missingRoles.Remove(catalog.Job(leaderRun.JobId).PartyRole);
        // CompanionPlanner: jobs complement the leader, level sync to the leader, promoted job at its level, gear "mirror-leader".
        var plans = CompanionPlanner.PlanRoles(catalog, leaderRun.JobId, leaderRun.PermanentLevelAtEntry, missingRoles);
        var leaderWeapon = WeaponOf(runs.GetCharacter(owner, leaderRun.CharacterId), leaderRun);
        var legacyIds = Enumerable.Range(0,3).Select(slot => "companion-" + StableId(leaderRun.CharacterId + ":" + slot)).ToArray();
        var careers = runs.ListCharacters(aiOwner).ToDictionary(career => career.CharacterId);
        var used = new HashSet<string>(StringComparer.Ordinal);
        var rosterIds = legacyIds.Concat(new[]{"tank:0","tank:1","healer:0","healer:1","damage:0","damage:1","damage:2","damage:3"}
            .Select(slot => "companion-" + StableId(leaderRun.CharacterId + ":" + slot)));
        var names = rosterIds.Where(careers.ContainsKey).Select(id => careers[id].DisplayName).ToHashSet(StringComparer.Ordinal);
        names.UnionWith(party.Members.Values.Select(member => member.Profile.Career.DisplayName));
        var kept = CompanionPlanner.KeepRosterJobs(plans, careers, rosterIds, used);
        for (var index = 0; index < plans.Count; index++)
        {
            var plan = plans[index];
            var role = plan.Role;
            var roleSlot = plans.Take(index).Count(other => other.Role == role);
            var roleId = "companion-" + StableId(leaderRun.CharacterId + ":" + role + ":" + roleSlot);
            var id = kept[index] ?? legacyIds.Prepend(roleId).FirstOrDefault(candidate => !used.Contains(candidate) &&
                careers.TryGetValue(candidate,out var career) && catalog.Job(career.SelectedJobId).PartyRole == role)
                ?? (index<legacyIds.Length && !careers.ContainsKey(legacyIds[index]) && !used.Contains(legacyIds[index]) ? legacyIds[index] : roleId);
            // A slot id already taken by a kept companion of another plan: the next free slot of the role.
            if (kept[index] is null && used.Contains(id)) id = Enumerable.Range(0, 8).Select(slot => "companion-" + StableId(leaderRun.CharacterId + ":" + role + ":" + slot)).First(candidate => !used.Contains(candidate));
            used.Add(id);
            var existing = careers.GetValueOrDefault(id);
            if (existing is null)
            {
                var starter = catalog.Job(plan.JobId).BaseJobId ?? plan.JobId;
                var name = new[] { "璃奈", "蘇恩", "梅爾", "洛恩", "艾妲", "席諾", "希露", "瑟雅", "米娜", "艾洛", "希里", "奈亞", "洛伊" }.First(candidate => !names.Contains(candidate));
                names.Add(name);
                runs.CreateCharacter(ServerOperation(aiOwner, id, "create"), starter, name);
            }
            var profile = runs.GetCharacter(aiOwner, id);
            var operation = ServerOperation(aiOwner, id, "enter-companion-" + leaderRun.Id);
            var expectedId = id + ":" + operation.Id;
            if (profile.Career.LastSettlementRunId == expectedId || profile.Run is { } terminal && terminal.Id == expectedId && terminal.Phase != RunPhase.Active)
                continue;
            var sameRun = profile.Run?.Id == expectedId;
            if (!sameRun && profile.Run is not null)
            {
                if (profile.Run.Phase == RunPhase.Active) runs.FailRun(ServerOperation(aiOwner, id, "abandon-" + profile.Run.Id));
                runs.SettleRun(ServerOperation(aiOwner, id, "settle-" + profile.Run.Id), profile.Run.Id);
                profile = runs.GetCharacter(aiOwner, id);
            }
            if (!sameRun)
            {
                profile = runs.ApplyCompanionPlan(ServerOperation(aiOwner, id, "companion-plan-" + leaderRun.Id), plan);
                if (runs.PermanentLevel(profile.Career, plan.JobId) < party.Route.Dungeon.MinimumPermanentLevel) continue;
                profile = runs.EnterRun(operation, party.Route.Dungeon, plan.BuildId, StableSeed(id + leaderRun.Id));
            }
            foreach (var defeated in party.CompletedBosses.Where(boss => !profile.Run!.DefeatedBosses.Contains(boss)).ToArray())
                profile = runs.RecordBossDefeat(ServerOperation(aiOwner, id, "companion-checkpoint-" + profile.Run!.Id + "-" + defeated), defeated);
            AddParticipant(party, aiOwner, profile, true, leaderWeapon);
        }
    }

    /// <summary>Main-hand weapon power and readiness of a character for its run (same filter as <see cref="AddParticipant"/>).</summary>
    private (int Power, bool Ready) WeaponOf(CharacterView profile, RunState run)
    {
        var mainHand = profile.Career.Equipment.TryGetValue("weapon", out var itemId) && equipment.TryGetValue(itemId, out var item) &&
            item.Slot == "weapon" && item.RequiredLevel <= run.PermanentLevelAtEntry && profile.Career.OwnedEquipment.Contains(item.Id) ? item : null;
        var ready = mainHand?.SupportsJob(run.JobId) == true;
        return (ready ? mainHand!.WeaponPower : 0, ready);
    }

    private CharacterView RecoverParty(string owner, CharacterView profile)
    {
        var run = profile.Run!;
        if (run.Intermission is {FinalEncounter:false,Status:"pending" or "trial"} choice &&
            encounters.Get(run.DungeonId).Stages[^1].Id == choice.NextEncounterId)
            profile = runs.RestoreFinalIntermission(ServerOperation(owner,run.CharacterId,"final-intermission-" + run.Id),choice.NextEncounterId);
        if (profile.Run!.Intermission is {Status:"pending"} expired && DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() >= expired.DeadlineUtcMs)
            profile = runs.ResolveIntermission(ServerOperation(owner,run.CharacterId,expired.Id + "-timeout"),expired.NextEncounterId,"timeout");
        var party = StartParty(owner, profile);
        logger.LogInformation("Recovered saved run {RunId} in {RouteId} at stage {Stage}.", profile.Run!.Id, party.Route.Dungeon.Id, party.Stage);
        return profile;
    }

    private void RequireStoryBattleAccess(Career career, EncounterSet route)
    {
        if (!campaign.CanEnterStoryBattle(career,route.Dungeon.Id))
            throw new RuleException("msq-battle-unavailable","請先接取這場戰鬥所屬的主線任務。");
    }

    private Party StartParty(string owner, CharacterView profile)
    {
        var run = profile.Run!;
        var route = encounters.Get(run.DungeonId);
        // Original collision where the route's scene is bound (Toto-Rak f1r1); legacy arena bounds or open floor otherwise.
        ICombatGeometry? geometry = (ICombatGeometry?)territories.CombatGeometry(route) ?? route.Bounds;
        var party = new Party("party-" + Guid.NewGuid().ToString("N"), new CombatWorld(catalog, geometry: geometry), route);
        party.CompletedBosses.UnionWith(run.DefeatedBosses);
        while (party.Stage < route.Stages.Count - 1)
        {
            var required = route.StageObjectives(party.Stage).ToArray();
            if (required.Length == 0 || required.Any(id => !party.CompletedBosses.Contains(id))) break;
            party.Stage++;
        }
        party.World.SpawnEncounter(route.Stages[party.Stage]);
        AddParticipant(party, owner, profile, false);
        // The one remembered companion setting (territory-companions, default on) also covers instanced runs: since companions
        // are level-synced to the leader (CompanionPlanner) they always qualify, so dismissing them is the way to play solo.
        if (route.SceneKey is not ("job-trial" or "field-hunt") && profile.Career.FieldCompanions) AddCompanions(party, owner, run);
        parties.Add(party.Id, party);
        foreach (var member in party.Members.Values) characterParties[member.CharacterId] = party.Id;
        return party;
    }

    private Party OwnedParty(string characterId) => characterParties.TryGetValue(characterId, out var id) && parties.TryGetValue(id, out var party)
        ? party : throw new RuleException("no-active-party", characterId);

    private void Sync(string characterId, CharacterView profile)
    {
        if (!characterParties.TryGetValue(characterId, out var id) || !parties.TryGetValue(id, out var party)) return;
        profile = runs.GetCharacter(profile.Career.OwnerId, characterId);
        party.Members[characterId].Profile = profile;
        if (profile.Run is not null) party.World.SyncLoadout(characterId, profile.Run);
    }

    private void TickParty(Party party)
    {
        if (party.Finished) return;
        var beforeTick = party.World.Tick;
        foreach (var member in party.Members.Values.Where(member => !member.IsAi && beforeTick - member.LastMoveTick > 18))
            party.World.SetMoveInput(member.CharacterId, 0, 0);
        party.World.Advance();
        var snapshot = party.World.Snapshot();
        var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        foreach (var member in party.Members.Values)
        {
            if (member.Profile.Run?.Intermission is { Status: "pending" } choice && now >= choice.DeadlineUtcMs)
                ResolveIntermission(member,choice.NextEncounterId,"timeout");
        }
        foreach (var combatEvent in snapshot.Events.Where(combatEvent => combatEvent.Sequence > party.LastEventSequence))
        {
            if (combatEvent is {Kind:"damage" or "healed", Amount:>0,SourceActionId:>0,InstanceId:{ } cast} &&
                cast.LastIndexOf(':') is var split && split>0 && cast[..split]==combatEvent.ActorId &&
                party.Members.TryGetValue(combatEvent.ActorId,out var pupil) && !pupil.IsAi)
            {
                foreach (var quest in catalog.JobQuests.Where(q => q.RequiredActions>0 &&
                        pupil.Profile.Career.JobQuests.GetValueOrDefault(q.QuestId)?.Status=="active" &&
                        (q.BaseJobId==pupil.Profile.Career.SelectedJobId || q.AnyCombatClass || pupil.Profile.Career.StudyJobId==q.BaseJobId)))
                {
                    var runId=pupil.Profile.Run!.Id;
                    runs.RecordJobPractice(ServerOperation(pupil.OwnerId,pupil.CharacterId,$"practice-{runId}-{snapshot.EncounterId}-{quest.QuestId}-{cast}"),quest.QuestId,runId);
                    pupil.Profile=runs.GetCharacter(pupil.OwnerId,pupil.CharacterId);
                }
            }
            var affected = combatEvent.Kind == "actor-downed" ? combatEvent.ActorId
                : combatEvent is { Kind: "enemy-hit", Detail: "avoidable-ground" } ? combatEvent.TargetId : null;
            if (affected != null && party.Members.TryGetValue(affected, out var hitMember))
                ResolveIntermission(hitMember,snapshot.EncounterId,"hit");
            if (combatEvent.Kind == "enemy-defeated" && combatEvent.TargetId is not null && !party.ProcessedEnemies.Contains(combatEvent.TargetId))
            {
                RewardEnemy(party, combatEvent.TargetId, Math.Max(0, combatEvent.Amount));
                party.ProcessedEnemies.Add(combatEvent.TargetId);
            }
            party.LastEventSequence = Math.Max(party.LastEventSequence, combatEvent.Sequence);
        }
        if (snapshot.EncounterComplete)
        {
            if (!party.StageRewardsCommitted)
            {
                foreach (var actor in snapshot.Actors)
                    if (party.Members.TryGetValue(actor.Id, out var member))
                        ResolveIntermission(member,snapshot.EncounterId,actor.Health > 0 ? "clear" : "hit");
                var nextEncounter = party.Route.Stages.ElementAtOrDefault(party.Stage + 1)?.Id;
                var stageObjective=party.Route.UsesStageObjectives;
                var objectives=stageObjective ? new[]{snapshot.EncounterId} : snapshot.Enemies
                    .Where(enemy => enemy.IsBoss && enemy.Health <= 0 && party.Route.Dungeon.RequiredBossIds.Contains(enemy.Id)).Select(e=>e.Id).ToArray();
                foreach (var objective in objectives)
                {
                    foreach (var member in party.Members.Values)
                    {
                        runs.RecordBossDefeat(ServerOperation(member.OwnerId, member.CharacterId,
                            "boss-" + member.Profile.Run!.Id + "-" + objective), objective, stageObjective?0:200,stageObjective?null:nextEncounter,
                            nextEncounter != null && party.Stage + 2 == party.Route.Stages.Count);
                        member.Profile = runs.GetCharacter(member.OwnerId, member.CharacterId);
                        if (member.IsAi && member.Profile.Run?.Intermission is {Status:"pending"} choice)
                            member.Profile = runs.ChooseIntermission(ServerOperation(member.OwnerId,member.CharacterId,
                                "ai-intermission-" + choice.Id),choice.Id,"safe");
                    }
                }
                party.StageRewardsCommitted = true;
                party.CompletedBosses.UnionWith(objectives);
            }
            if (party.Stage == party.Route.Stages.Count - 1)
            {
                foreach (var member in party.Members.Values)
                {
                    var profile = runs.GetCharacter(member.OwnerId, member.CharacterId);
                    if (profile.Run?.Phase != RunPhase.Completed) throw new InvalidOperationException("All required bosses must be defeated before stage completion.");
                    if (member.IsAi) runs.SettleRun(ServerOperation(member.OwnerId, member.CharacterId,
                        "settle-" + profile.Run!.Id), profile.Run.Id);
                }
                party.World.EndJumps();
                party.Finished = true;
            }
            else if (party.NextStageTick == 0) party.NextStageTick = snapshot.Tick + 180;
            else if (snapshot.Tick >= party.NextStageTick)
            {
                party.Stage++;
                party.StageRewardsCommitted = false;
                party.NextStageTick = 0;
                party.World.SpawnEncounter(party.Route.Stages[party.Stage]);
            }
        }
        else if (snapshot.Actors.Count > 0 && snapshot.Actors.All(actor => actor.Health <= 0))
        {
            foreach (var member in party.Members.Values)
            {
                member.Profile = runs.FailRun(ServerOperation(member.OwnerId, member.CharacterId, "fail-" + member.Profile.Run!.Id));
                if (member.IsAi) runs.SettleRun(ServerOperation(member.OwnerId, member.CharacterId, "settle-" + member.Profile.Run!.Id), member.Profile.Run.Id);
            }
            party.World.EndJumps();
            party.Finished = true;
        }
    }

    private void ResolveIntermission(Participant member, string encounter, string outcome)
    {
        if (member.Profile.Run?.Intermission is not { Status: "pending" or "trial" } choice ||
            choice.NextEncounterId != encounter) return;
        runs.ResolveIntermission(ServerOperation(member.OwnerId,member.CharacterId,choice.Id + "-" + outcome),encounter,outcome);
        member.Profile = runs.GetCharacter(member.OwnerId,member.CharacterId);
    }

    private void RewardEnemy(Party party, string enemyId, int experience)
    {
        foreach (var member in party.Members.Values)
        {
            var run = member.Profile.Run!;
            runs.AwardRunExperience(ServerOperation(member.OwnerId, member.CharacterId,
                "enemy-" + run.Id + "-" + enemyId), experience, experience > 0 ? 40 : 0);
            if (!member.IsAi)
            {
                var earned = party.Drops[enemyId].Where(drop=>!drop.OnlyForCurrentJob ||
                    equipment.TryGetValue(drop.Loot.ItemId,out var weapon) && weapon.AllowedJobs?.Contains(run.JobId)==true)
                    .Where(drop => StableSeed("loot/" + run.Id + "/" + enemyId + "/" + drop.Loot.ItemId)
                    % 1000 < (ulong)drop.ChancePerThousand).Select(drop => drop.Loot).ToArray();
                if (earned.Length > 0)
                    runs.AwardEnemyLoot(ServerOperation(member.OwnerId, member.CharacterId, "loot-" + run.Id + "-" + enemyId), earned);
            }
            member.Profile = runs.GetCharacter(member.OwnerId, member.CharacterId);
            if (member.IsAi)
            {
                while (member.Profile.Run?.Offers is { } offer)
                {
                    var build = catalog.Build(member.Profile.Run.BuildId);
                    var selected = offer.Options.OrderByDescending(option => build.Prefers(catalog.Ability(option.AbilityId)))
                        .ThenBy(option => option.AbilityId, StringComparer.Ordinal).First();
                    runs.SelectAbility(ServerOperation(member.OwnerId, member.CharacterId, "choice-" + offer.Id),
                        offer.Id, selected.AbilityId, selected.ReplacementRequired ? selected.ReplaceableAbilityIds[0] : null);
                    member.Profile = runs.GetCharacter(member.OwnerId, member.CharacterId);
                }
            }
            party.World.SyncLoadout(member.CharacterId, member.Profile.Run!);
        }
    }

    private void DetachSettledCharacter(string characterId, string runId)
    {
        if (!characterParties.TryGetValue(characterId, out var partyId) || !parties.TryGetValue(partyId, out var party)) return;
        if (party.Members[characterId].Profile.Run?.Id != runId) return;
        characterParties.Remove(characterId);
        if (party.Members.Values.Any(member => !member.IsAi && characterParties.GetValueOrDefault(member.CharacterId) == partyId)) return;
        foreach (var member in party.Members.Values)
            if (characterParties.GetValueOrDefault(member.CharacterId) == partyId) characterParties.Remove(member.CharacterId);
        parties.Remove(partyId);
    }

    private static Operation ServerOperation(string owner, string character, string purpose) =>
        new("authority-" + StableId(character + "\0" + purpose), owner, character);
    private static string StableId(string value) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)))[..24].ToLowerInvariant();
    private static ulong StableSeed(string value) => BitConverter.ToUInt64(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
    private static void ValidateRequestId(string id)
    {
        if (string.IsNullOrWhiteSpace(id) || id.Length > 96 || id.Any(char.IsControl)) throw new RuleException("invalid-request-id", "Use a nonempty request ID of at most 96 characters.");
    }
}
