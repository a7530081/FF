namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // Two active targets, one health pool. A removed actor cannot be replaced by
    // a new spawn of the same name. Only DamageEnemy can record a lethal impact.
    private sealed record SharedPair(EnemyState Body, EnemyState Part)
    {
        public bool Defeated { get; set; }
    }
    private SharedPair? fieldPair;
    private bool PairPresent(SharedPair pair) => enemies.Count==2 &&
        ReferenceEquals(pair.Body,enemies.GetValueOrDefault(pair.Body.Definition.Id)) &&
        ReferenceEquals(pair.Part,enemies.GetValueOrDefault(pair.Part.Definition.Id));

    public bool BindFieldHealth(string bodyId,string partId)
    {
        if (encounterId!=OpenFieldEncounterId || enemies.Count!=2 ||
            fieldPair is {} prior && PairPresent(prior) || encounterHold!=null || protectedWave!=null ||
            !enemies.TryGetValue(bodyId,out var body) || !enemies.TryGetValue(partId,out var part) ||
            ReferenceEquals(body,part) || !body.Attackable || !part.Attackable ||
            !body.Definition.IsBoss || part.Definition.IsBoss || part.Definition.ExperienceReward!=0 ||
            body.Health!=part.Health || body.Health!=body.Definition.MaxHealth || part.Health!=part.Definition.MaxHealth ||
            body.Definition.Phases is {Count:>0} || part.Definition.Phases is {Count:>0}) return false;
        fieldPair=new(body,part);
        return true;
    }

    public bool FieldPairDefeated(string bodyId,string partId) =>
        fieldPair is {Defeated:true} pair && pair.Body.Definition.Id==bodyId && pair.Part.Definition.Id==partId &&
        pair.Body.Health==0 && pair.Part.Health==0 && PairPresent(pair);

    // Preserve the actual target in each hit event. Redirect only defeat, XP
    // and encounter completion to the primary body, including a lethal DoT.
    private EnemyState MirrorFieldHealth(SharedPair pair,EnemyState hit)
    {
        if (!PairPresent(pair)) { fieldPair=null; return hit; }
        var other=ReferenceEquals(hit,pair.Body) ? pair.Part : pair.Body;
        other.Health=hit.Health;
        if (hit.Health!=0) return hit;
        pair.Defeated=true;
        pair.Part.Telegraph=null;
        pair.Part.PendingAttack=null;
        pair.Part.Dots.Clear();
        return pair.Body;
    }
}
