namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private enum LinkEffect { Regeneration, Power }
    private sealed record EnemyLink(EnemyState Source, EnemyState Recipient, double? Range,
        int Heal, double Power, long StartedAt);
    private Dictionary<(string Id, LinkEffect Effect),EnemyLink>? enemyLinks;

    // Link lifetimes belong to the actual spawns, not their display names or reusable ids.
    private bool LinkLive(EnemyLink link)
    {
        bool Engaged(EnemyState mob)
        {
            if (mob.Health<=0 || !enemies.TryGetValue(mob.Definition.Id,out var current) ||
                !ReferenceEquals(mob,current)) return false;
            foreach (var (id,value) in mob.Enmity)
                if (value>0 && actors.TryGetValue(id,out var actor) && actor.Health>0) return true;
            return false;
        }
        return Engaged(link.Source) && Engaged(link.Recipient) &&
            (link.Range is not double limit || link.Source.Position.Distance3D(link.Recipient.Position)<=limit);
    }

    /// <summary>Both spawns need positive enmity toward a living actor. Optional range is inclusive
    /// 3D metres, without a line-of-sight requirement. An expired link must be established again.
    /// One source per effect per recipient. A two-effect request succeeds or fails as a unit.
    /// Healing starts one second later. Power modifies direct enemy attacks, not ground or poison ticks.</summary>
    public bool TryLinkEnemies(string sourceId, string recipientId, int healPerSecond=0,
        double damageMultiplier=1, double? maxDistance=null)
    {
        if (string.IsNullOrWhiteSpace(sourceId) || string.IsNullOrWhiteSpace(recipientId) ||
            sourceId==recipientId || healPerSecond<0 || !double.IsFinite(damageMultiplier) ||
            damageMultiplier<1 || (healPerSecond==0 && damageMultiplier==1) ||
            (maxDistance is double radius && (!double.IsFinite(radius) || radius<=0)) ||
            !enemies.TryGetValue(sourceId,out var source) || !enemies.TryGetValue(recipientId,out var recipient))
            return false;
        var link=new EnemyLink(source,recipient,maxDistance,healPerSecond,damageMultiplier,Tick);
        if (!LinkLive(link)) return false;
        bool Occupied(LinkEffect effect) => enemyLinks is not null &&
            enemyLinks.TryGetValue((recipientId,effect),out var old) && LinkLive(old);
        if ((healPerSecond>0 && Occupied(LinkEffect.Regeneration)) ||
            (damageMultiplier>1 && Occupied(LinkEffect.Power))) return false;
        enemyLinks ??= new();
        if (healPerSecond>0) enemyLinks[(recipientId,LinkEffect.Regeneration)]=link;
        if (damageMultiplier>1) enemyLinks[(recipientId,LinkEffect.Power)]=link;
        return true;
    }

    public bool UnlinkEnemy(string recipientId) => RemoveLinks(recipientId,null);
    public bool UnlinkEnemy(string recipientId,string sourceId) =>
        !string.IsNullOrWhiteSpace(sourceId) && RemoveLinks(recipientId,sourceId);

    private bool RemoveLinks(string recipientId,string? sourceId)
    {
        if (enemyLinks is not { } links) return false;
        bool Remove(LinkEffect effect)
        {
            var key=(recipientId,effect);
            return links.TryGetValue(key,out var link) &&
                (sourceId is null || link.Source.Definition.Id==sourceId) && links.Remove(key);
        }
        bool removed=Remove(LinkEffect.Regeneration) | Remove(LinkEffect.Power);
        if (links.Count==0) enemyLinks=null;
        return removed;
    }

    private void UpdateEnemyLinks()
    {
        if (enemyLinks is not { } links) return;
        // Dictionary.Remove during enumeration is supported on .NET 8.
        foreach (var (key,link) in links)
        {
            if (!LinkLive(link)) { links.Remove(key); continue; }
            if (key.Effect!=LinkEffect.Regeneration || Tick<=link.StartedAt ||
                (Tick-link.StartedAt)%TicksPerSecond!=0) continue;
            var target=link.Recipient;
            int amount=Math.Min(link.Heal,target.Definition.MaxHealth-target.Health);
            if (amount<=0) continue;
            target.Health+=amount;
            Emit("enemy-link-heal",link.Source.Definition.Id,key.Id,null,amount,0,null);
        }
        if (links.Count==0) enemyLinks=null;
    }

    // Snapshot once per impact. Downing a source's last target in the middle of
    // an AoE must not change the power applied to later actors in that same hit.
    private double LinkedPower(EnemyState enemy) =>
        enemyLinks is not null &&
        enemyLinks.TryGetValue((enemy.Definition.Id,LinkEffect.Power),out var link) &&
        ReferenceEquals(link.Recipient,enemy) && LinkLive(link) ? link.Power : 1;

    private static int LinkedDamage(double power,int amount) =>
        power<=1 || amount<=0 ? amount :
        power>=int.MaxValue/(double)amount ? int.MaxValue : (int)Math.Round(amount*power);
}
