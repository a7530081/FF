namespace Reimagined.Runs;

public sealed partial class RunService
{
    // The bridge has already validated the interaction and the server's current position.
    // Resolve the step from the attached catalogue again, never from a client-supplied target.
    public QuestOutcome ApplyMsqBatch(Operation operation, MsqBatchCatalog catalog, int id, int seq, string action, int choice)
    {
        if (!MsqBatchCatalog.Enabled || !catalog.Routes.TryGetValue(id, out var route) ||
            !ReferenceEquals(catalog.Catalog, QRules().Catalog) ||
            !ReferenceEquals(catalog.Catalog.Find(id), route.Definition) || !route.Definition.BatchRoute)
            return Refuse(action,id,"batch-unavailable");
        var step = route.Steps.FirstOrDefault(s => s.Seq == seq);
        if (step is not { Block:"", Sites.Count:1 } || step.Op != action)
            return Refuse(action,id,"batch-stage-blocked");
        var def = route.Definition;
        if (action == "complete" && seq == 255)
            return QuestCompleteCore(operation,id,def.ReceiverNpc,choice,false,batch:route);
        if (choice != -1 || (seq == 0 ? action != "accept" : action is not ("talk" or "interact")))
            return Refuse(action,id,"batch-stage-invalid");
        return store.Mutate(operation, new { kind = "batch-step", operation.CharacterId, id, seq, action }, state =>
        {
            var career = Own(state, operation);
            RequireOutsideRunOrField(state, career);
            var log = LogOf(career);
            if (action == "accept")
            {
                var snapshot = Snap(career);
                if (MsqBatchEligibility.Block(route,snapshot,KnownClears(career),ItemRules().Items) is {} why)
                    return Refuse(action,id,why);
                var (progress, entry) = QRules().Accept(log,def,snapshot.JobId);
                return new QuestOutcome(action,id,true,null,entry,false,false,null,[],progress.Slot);
            }
            if (BatchProgressBlock(career,def,seq) is {} block) return Refuse(action,id,block);
            var current = log.Active[id];
            QuestRules.Advance(def,current);
            return new QuestOutcome(action,id,true,null,QuestRules.View(id,current),false,false,null,[],current.Slot);
        });
    }

    // Deny only affected payments if the current projection could not be loaded.
    // The 34 MSQ sources come from the pinned flight-progress/main.json. Checking
    // membership in zone.Main as well prevents claiming against a stale attachment.
    private bool BatchCurrentUnavailable(int id) => (id is
        67144 or 67153 or 67170 or 67183 or 67196 or 67200 or 67201 or 67202 or 67203 or
        67204 or 68026 or 68035 or 68052 or 68069 or 68082 or 68089 or 68840 or 68856 or
        68876 or 69157 or 69179 or 69189 or 69931 or 69943 or 69952 or 69973 or 69984 or
        69999 or 70424 or 70431 or 70445 or 70461 or 70480 or 70494) &&
        (flightRequirements is not { } data || !data.Values.Any(zone => zone.Main.Contains(id)));

    private string? BatchProgressBlock(Career career, QuestDef q, int seq)
    {
        if (!MsqBatchCatalog.Enabled || !q.BatchRoute) return "batch-disabled";
        var log = LogOf(career);
        if (!log.Active.TryGetValue(q.Id,out var p) || p.BatchVersion != 1 || p.Seq != seq ||
            log.Completed.Contains(q.Id) || !q.Previous.All(log.Completed.Contains)) return "batch-stage-invalid";
        var job = career.SelectedJobId;
        if (QuestCatalog.ClassJobIds.GetValueOrDefault(job) <= 0 || !ItemRules().Items.CategoryAllows(142,job))
            return "class";
        return Level(career,job) < q.Level ? "level" : null;
    }
}
