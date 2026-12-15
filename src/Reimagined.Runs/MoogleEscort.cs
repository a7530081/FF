namespace Reimagined.Runs;

// Transient, one instance per field session. Only the host can supply a guard
// actor or confirm arrival. No radius, waypoint, wave or quest credit inferred.
public sealed class MoogleEscort
{
    public sealed record Attempt(RunService.FieldStation Station, Guid Id, string Actor);
    public enum Contact { Ignore, Lost, Waiting, ArrivalCandidate }
    private Attempt? current;
    private bool reached;

    private static bool Eligible(RunService.FieldStation station, ClientQuestLog log) =>
        station is { Quest:66726, Territory:152, Stage:4, Attempt:>0 } &&
        !string.IsNullOrWhiteSpace(station.Owner) && !string.IsNullOrWhiteSpace(station.Character) &&
        log.Active.TryGetValue(66726, out var q) && q.Seq==4 &&
        !log.Completed.Contains(66726) && q.Counters.GetValueOrDefault("UI8AL")==0;

    public Attempt? Begin(RunService.FieldStation station, ClientQuestLog log, int npc, int instance,
        int guardLayout, string actor, bool confirmed)
    {
        if (current != null || !confirmed || !Eligible(station,log) ||
            (npc,instance,guardLayout)!=(1008276,4491855,4515258) || string.IsNullOrWhiteSpace(actor)) return null;
        reached=false;
        return current=new Attempt(station,Guid.NewGuid(),actor);
    }

    public bool Owns(Attempt attempt, RunService.FieldStation station, ClientQuestLog log) =>
        current != null && current==attempt && current.Station==station && Eligible(station,log);

    public bool Revoke(Attempt attempt)
    {
        if (current==null || current!=attempt) return false;
        current=null;
        reached=false;
        return true;
    }

    public bool ObserveArrival(Attempt attempt, RunService.FieldStation station, ClientQuestLog log)
    {
        if (!Owns(attempt,station,log) || reached) return false;
        reached=true;
        return true;
    }

    public Contact Inspect(RunService.FieldStation station, ClientQuestLog log, int obj, int instance,
        Attempt? actor, bool? alive)
    {
        if (!Eligible(station,log) || (obj,instance)!=(2003347,4550125) || alive is null) return Contact.Ignore;
        if (current==null) return actor==null && alive==false ? Contact.Lost : Contact.Ignore;
        if (actor==null || !Owns(actor,station,log)) return Contact.Ignore;
        if (alive==false)
        {
            Revoke(actor);
            return Contact.Lost;
        }
        return reached ? Contact.ArrivalCandidate : Contact.Waiting;
    }
}
