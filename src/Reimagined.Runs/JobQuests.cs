namespace Reimagined.Runs;

public sealed record QuestNpc(int Id, string Name, int TerritoryId, int LevelRow, double[] Position);
public sealed record JobQuestStep(string Id,string Label,int ObjectId,string ObjectName,int TerritoryId,int LevelRow,
    double[] Position,int GrantsEventItemId=0,int RequiresEventItemId=0);
public sealed record JobQuestSource(int ClassJobId,string JobId,string JobName,int ClassJobParent,int StartingLevel,
    int QuestId,string Name,int RequiredLevel,IReadOnlyList<int> SourcePreviousQuestIds,QuestNpc Issuer,QuestNpc Receiver,
    int SoulCrystalItemId,bool Playable);
public sealed record JobQuestDefinition(int QuestId,string Name,string BaseJobId,string TargetJobId,string Kind,
    int RequiredLevel,int RequiredClassQuestId,int RequiredMsqId,IReadOnlyList<int> SourcePreviousQuestIds,
    QuestNpc Issuer,QuestNpc Receiver,string Objective,IReadOnlyList<string> SourceObjectives,int RequiredActions,
    string? RequiredRouteId,int SoulCrystalItemId,bool QualificationOnly=false,bool AnyCombatClass=false,
    IReadOnlyList<string>? QualifiedTargetJobIds=null,bool RequiresArmoury=false,string? EnrollsJobId=null,int AlternativeRequiredClassQuestId=0,
    IReadOnlyList<JobQuestStep>? ObjectiveSteps=null,int TurnInEventItemId=0,string? EventItemName=null,int RewardActionId=0,
    IReadOnlyList<string>? GatesAbilityIds=null);
/// <summary>A job quest the character can take now (level reached, prerequisites met), shown without any menu.</summary>
public sealed record JobQuestOfferView(int QuestId,string Name,string Kind,string JobId,int RequiredLevel,QuestNpc Issuer,QuestNpc Receiver,
    string Objective,int RequiredActions,bool OneInteraction,IReadOnlyList<string> GatesAbilityIds);
/// <summary>An ability the character's level allows but whose class/job quest is not done yet (the skill stays unavailable).</summary>
public sealed record QuestLockedAbilityView(string AbilityId,string Name,int Level,int QuestId,string QuestName,string QuestStatus);
public sealed record JobQuestStateView(IReadOnlyList<JobQuestOfferView> Offers,IReadOnlyList<QuestLockedAbilityView> LockedAbilities,
    string Command="job-quest-interact");
public sealed class JobQuestProgress
{
    public string Status { get; set; } = "active";
    public int Actions { get; set; }
    public int StepIndex { get; set; }
    public int HeldEventItemId { get; set; }
}

public sealed partial class RunService
{
    private JobQuestDefinition JobQuest(int questId) => catalog.JobQuests.FirstOrDefault(q => q.QuestId==questId)
        ?? throw Error("job-quest-unavailable");

    public CharacterView AcceptJobQuest(Operation op,int questId,int npcId) => store.Mutate(op,
        new {kind="job-quest-accept",op.CharacterId,questId,npcId},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var quest=JobQuest(questId);
            if (quest.Issuer.Id!=npcId) throw Error("wrong-job-quest-npc");
            if (AcceptBlock(career,quest) is { } blocked) throw Error(blocked);
            var study=quest.QualificationOnly && !quest.AnyCombatClass;
            if (study)
            {
                career.Progress.TryAdd(quest.BaseJobId,new JobProgress());
                career.StudyJobId=quest.BaseJobId;
            }
            career.JobQuests[questId]=new() {Status=quest.RequiredActions==0 && quest.RequiredRouteId==null && quest.ObjectiveSteps is not {Count:>0} ? "ready":"active"};
            return View(state,career);
        });

    /// <summary>Why the character cannot accept this quest now (null: it can). Same rules for accepting and for offers.</summary>
    private string? AcceptBlock(Career career,JobQuestDefinition quest)
    {
        if (OriginalOwnsJobQuest(quest)) return "original-job-quest-required";
        if (quest.RequiresArmoury && !career.UnlockFlags.Contains("armoury") &&
            !catalog.JobQuests.Any(q=>q.Kind=="class" && q.RequiredLevel==10 && !q.QualificationOnly &&
                career.JobQuests.GetValueOrDefault(q.QuestId)?.Status=="completed")) return "armoury-not-unlocked";
        if (quest.Kind=="enrollment" && quest.BaseJobId==career.OriginalClass ||
            quest.Kind=="class" && !quest.QualificationOnly && quest.RequiredLevel==1 &&
            quest.BaseJobId!=career.OriginalClass) return "wrong-guild-enrollment";
        var study=quest.QualificationOnly && !quest.AnyCombatClass;
        var level=study ? career.Progress.GetValueOrDefault(quest.BaseJobId)?.Level ?? 1 :
            Level(career,quest.AnyCombatClass ? career.SelectedJobId : quest.BaseJobId);
        if (!study && !quest.AnyCombatClass && career.SelectedJobId!=quest.BaseJobId || level<quest.RequiredLevel)
            return "job-quest-level-or-class";
        if (career.JobQuests.ContainsKey(quest.QuestId)) return "job-quest-already-accepted";
        if (quest.Kind=="promotion" && (career.UnlockedJobs.Contains(quest.TargetJobId) || career.QualifiedJobs.Contains(quest.TargetJobId)))
            return "job-already-unlocked";
        if (quest.RequiredClassQuestId!=0 && !PrerequisiteDone(career,quest.RequiredClassQuestId) &&
            (quest.AlternativeRequiredClassQuestId==0 || !PrerequisiteDone(career,quest.AlternativeRequiredClassQuestId)))
            return "class-quest-incomplete";
        if (quest.RequiredMsqId!=0 && !career.UnlockFlags.Contains("msq."+quest.RequiredMsqId))
            return "main-scenario-incomplete";
        return null;
    }

    /// <summary>
    /// A prerequisite counts when it was completed, or when it is a promotion whose job the career already holds (careers that
    /// got the job before the quest chain existed keep it and continue with the next job quest).
    /// </summary>
    private bool PrerequisiteDone(Career career,int questId) =>
        career.JobQuests.GetValueOrDefault(questId)?.Status=="completed" ||
        catalog.JobQuests.FirstOrDefault(q=>q.QuestId==questId) is {Kind:"promotion"} promotion &&
            (career.UnlockedJobs.Contains(promotion.TargetJobId) || career.QualifiedJobs.Contains(promotion.TargetJobId));

    /// <summary>Quests offered now (level reached, prerequisites met) and the abilities still locked behind a quest.</summary>
    public JobQuestStateView JobQuestState(Career career)
    {
        var offers=catalog.JobQuests.Where(q=>q.Kind is "class" or "job" or "promotion" && !q.QualificationOnly && AcceptBlock(career,q) is null)
            .OrderBy(q=>q.RequiredLevel).ThenBy(q=>q.QuestId)
            .Select(q=>new JobQuestOfferView(q.QuestId,q.Name,q.Kind,q.BaseJobId,q.RequiredLevel,q.Issuer,q.Receiver,q.Objective,q.RequiredActions,
                q.RequiredActions==0 && q.RequiredRouteId==null && q.ObjectiveSteps is not {Count:>0} && q.Issuer.Id==q.Receiver.Id,
                q.GatesAbilityIds ?? [])).ToArray();
        var job=catalog.Job(career.SelectedJobId);
        var level=Level(career,career.SelectedJobId);
        var locked=catalog.Abilities.Where(a=>a.RequiredQuestId>0 && a.MinPermanentLevel<=level && job.CanUseClassSkill(a) &&
                (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) &&
                !AbilityQuestDone(career,a.RequiredQuestId))   // E23: both quest paths (rules chain and original-route ClientQuests)
            .Select(a=>new QuestLockedAbilityView(a.Id,a.Name,a.MinPermanentLevel,a.RequiredQuestId,
                catalog.JobQuests.FirstOrDefault(q=>q.QuestId==a.RequiredQuestId)?.Name ?? "",
                career.JobQuests.GetValueOrDefault(a.RequiredQuestId)?.Status ?? "not-accepted"))
            .OrderBy(a=>a.Level).ThenBy(a=>a.AbilityId,StringComparer.Ordinal).ToArray();
        return new(offers,locked);
    }

    /// <summary>
    /// One interaction with an NPC (no-chore rule): turn in what is ready for this receiver, accept what this issuer offers,
    /// and when the accepted quest is already ready (no practice or steps) and the same NPC receives it, turn it in as well.
    /// </summary>
    public CharacterView InteractJobQuest(Operation op,int npcId,int? questId=null)
    {
        // The plan is decided once under the operation's receipt, so a retried interaction replays the same steps
        // (each step has its own derived operation id) instead of accepting the next quest in the chain.
        var plan=store.Mutate(op,new {kind="job-quest-interact",op.CharacterId,npcId,questId},state =>
        {
            var career=Own(state,op);
            var steps=new List<string>();
            foreach (var quest in catalog.JobQuests.Where(q=>q.Receiver.Id==npcId && (questId is null || q.QuestId==questId) &&
                         career.JobQuests.GetValueOrDefault(q.QuestId)?.Status=="ready"))
                steps.Add("finish:"+quest.QuestId);
            foreach (var quest in catalog.JobQuests.Where(q=>q.Issuer.Id==npcId && (questId is null || q.QuestId==questId) &&
                         !q.QualificationOnly && q.Kind is "class" or "job" or "promotion" && AcceptBlock(career,q) is null)
                         .OrderBy(q=>q.RequiredLevel).ThenBy(q=>q.QuestId).Take(1))
            {
                steps.Add("accept:"+quest.QuestId);
                if (quest.Receiver.Id==npcId && quest.RequiredActions==0 && quest.RequiredRouteId==null && quest.ObjectiveSteps is not {Count:>0})
                    steps.Add("finish:"+quest.QuestId);
            }
            if (steps.Count==0) throw Error("job-quest-nothing-here");
            return steps.ToArray();
        });
        foreach (var step in plan)
        {
            var id=int.Parse(step[(step.IndexOf(':')+1)..]);
            if (step.StartsWith("accept:")) AcceptJobQuest(op with {Id=op.Id+"-accept-"+id},id,npcId);
            else FinishJobQuest(op with {Id=op.Id+"-finish-"+id},id,npcId);
        }
        return GetCharacter(op.OwnerId,op.CharacterId);
    }

    public CharacterView AdvanceJobQuest(Operation op,int questId,string stepId,int objectId) => store.Mutate(op,
        new {kind="job-quest-step",op.CharacterId,questId,stepId,objectId},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var quest=JobQuest(questId);
            if (!quest.AnyCombatClass && career.SelectedJobId!=quest.BaseJobId) throw Error("job-quest-level-or-class");
            if (quest.ObjectiveSteps is not {Count:>0} steps ||
                career.JobQuests.GetValueOrDefault(questId) is not {Status:"active"} progress ||
                progress.StepIndex<0 || progress.StepIndex>=steps.Count) throw Error("job-quest-step-unavailable");
            var step=steps[progress.StepIndex];
            if (step.Id!=stepId || step.ObjectId!=objectId) throw Error("wrong-job-quest-step");
            if (step.RequiresEventItemId>0 && progress.HeldEventItemId!=step.RequiresEventItemId) throw Error("missing-job-quest-item");
            if (step.GrantsEventItemId>0) progress.HeldEventItemId=step.GrantsEventItemId;
            progress.StepIndex++;
            if (progress.StepIndex==steps.Count && quest.RequiredRouteId is null) progress.Status="ready";
            return View(state,career);
        });

    /// <summary>
    /// One effective hit or heal of the character's own cast (instance id) in its active run or field visit: counts for every
    /// active class/job quest practice of its job. The operation id is derived from the cast, so a cast counts once.
    /// </summary>
    public void RecordPracticeHit(string owner,string characterId,string runId,string cast,string scope)
    {
        var career=GetCharacter(owner,characterId).Career;
        foreach (var quest in catalog.JobQuests.Where(q=>q.RequiredActions>0 &&
                     career.JobQuests.GetValueOrDefault(q.QuestId)?.Status=="active" &&
                     (q.BaseJobId==career.SelectedJobId || q.AnyCombatClass || career.StudyJobId==q.BaseJobId)))
            RecordJobPractice(new Operation("practice-"+Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
                System.Text.Encoding.UTF8.GetBytes($"{characterId}|{runId}|{scope}|{quest.QuestId}|{cast}")))[..32].ToLowerInvariant(),owner,characterId),quest.QuestId,runId);
    }

    public CharacterView RecordJobPractice(Operation op,int questId,string runId) => store.Mutate(op,
        new {kind="job-quest-practice",op.CharacterId,questId,runId},state =>
        {
            var career=Own(state,op);
            var run=ActiveRun(state,career);
            var quest=JobQuest(questId);
            if (run.Id!=runId || !quest.AnyCombatClass && run.JobId!=quest.BaseJobId && career.StudyJobId!=quest.BaseJobId || quest.RequiredActions<=0)
                throw Error("invalid-job-quest-practice");
            if (career.JobQuests.GetValueOrDefault(questId) is {Status:"active"} progress &&
                ++progress.Actions>=quest.RequiredActions) progress.Status="ready";
            return View(state,career);
        });

    public CharacterView FinishJobQuest(Operation op,int questId,int npcId) => store.Mutate(op,
        new {kind="job-quest-finish",op.CharacterId,questId,npcId},state =>
        {
            var career=Own(state,op);
            RequireOutsideRunOrField(state,career);
            var quest=JobQuest(questId);
            if (quest.Receiver.Id!=npcId) throw Error("wrong-job-quest-npc");
            if (OriginalOwnsJobQuest(quest)) throw Error("original-job-quest-required");
            if (!quest.AnyCombatClass && career.SelectedJobId!=quest.BaseJobId && !(quest.QualificationOnly && career.StudyJobId==quest.BaseJobId))
                throw Error("job-quest-level-or-class");
            if (career.JobQuests.GetValueOrDefault(questId) is not {Status:"ready"} progress)
                throw Error("job-quest-not-ready");
            if (quest.TurnInEventItemId>0 && progress.HeldEventItemId!=quest.TurnInEventItemId)
                throw Error("missing-job-quest-item");
            progress.HeldEventItemId=0;
            progress.Status="completed";
            GrantQuestReward(career,questId);
            career.UnlockFlags.Add("jobquest."+questId);
            if (quest.Kind=="class" && !quest.QualificationOnly && quest.RequiredLevel==10)
                career.UnlockFlags.Add("armoury");
            if (quest.EnrollsJobId is { } admitted)
            {
                var nativeReward=catalog.QuestRewards.FirstOrDefault(r=>r.QuestId==questId)?.Fixed
                    .FirstOrDefault(g=>catalog.NativeItems.Any(i=>i.Id==g.ItemKey && i.Slot=="weapon"))?.ItemKey;
                var starter=nativeReward ?? catalog.Job(admitted).StarterEquipmentId ?? throw Error("unknown-starter-weapon");
                career.UnlockedJobs.Add(admitted);
                career.Progress.TryAdd(admitted,new JobProgress());
                career.OwnedEquipment.Add(starter);
                career.PreferredWeapons[admitted]=starter;
                SelectJobEquipment(career,admitted);
            }
            if (quest.Kind=="promotion")
            {
                career.QualifiedJobs.Add(quest.TargetJobId);
                var crystal="soul."+quest.SoulCrystalItemId;
                career.OwnedEquipment.Add(crystal);
                if (!quest.QualificationOnly)
                {
                    career.UnlockedJobs.Add(quest.TargetJobId);
                    SelectJobEquipment(career,quest.TargetJobId);
                }
                if (career.StudyJobId==quest.BaseJobId) career.StudyJobId=null;
            }
            return View(state,career);
        });

    public CharacterView SelectStudy(Operation op,string jobId) => store.Mutate(op,new {kind="job-study-select",op.CharacterId,jobId},state =>
    {
        var career=Own(state,op);
        RequireOutsideRun(career);
        if (!career.Progress.ContainsKey(jobId) || !catalog.JobQuests.Any(q=>q.QualificationOnly && !q.AnyCombatClass &&
            q.BaseJobId==jobId && career.JobQuests.ContainsKey(q.QuestId))) throw Error("job-study-unavailable");
        career.StudyJobId=jobId;
        return View(state,career);
    });
}
