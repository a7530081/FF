using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

internal static partial class Finale
{
    // A single owner even if the turnover between two server instances fails.
    sealed class HostLifetime : IDisposable
    {
        Bridge? current;
        public Bridge Start(Reimagined.OriginalFront.Args settings)
        {
            if (current!=null || !settings.SelfTest || settings.Port!=0 || settings.StateDir!=State)
                throw new InvalidDataException("isolated host only");
            current=new Bridge(settings) {
                QuestTrialIds=QuestTrial.FromEnvironment(), StationSwitches=StationTrial.FromEnvironment()
            };
            current.Load();
            return current;
        }
        public void Dispose()
        {
            var closing=current;
            current=null;
            closing?.Dispose();
        }
    }
#if THROUGH_DAWN
    static bool reconnected;
    static int[] DutyHistory()
    {
        var state=Act(new JsonObject {["type"]="duty-sync"}).Single(x=>(string?)x["type"]=="duty-state");
        Must(state["active"]==null,"unexpected active duty during handover");
        var cleared=state["cleared"]!.AsArray().Select(x=>(int)x!).Order().ToArray();
        Must(cleared.Distinct().Count()==cleared.Length,"duplicate clear history");
        return cleared;
    }
    static string AtHandover(Career c) => JsonSerializer.Serialize(new
    {
        c.CharacterId,c.SelectedJobId,c.Progress,c.Gil,c.RewardedQuestIds,c.ClientQuests,
        c.ClientInventory,c.QuestItems,c.ClientMail
    });
    static Bridge ReconnectAtDelivery(Bridge prior,HostLifetime lifetime)
    {
        const int quest=69412, desk=1006530, area=156;
        var c=Read();
        Must(!reconnected && ReferenceEquals(prior,host) && prior.CharacterId==actor && !prior.InDuty &&
             !fields.InQuestBattle(actor) && Zone==area && Step(quest)==255 && !c.RewardedQuestIds.Contains(quest) &&
             c.ClientQuests!.Active[quest].ReportTradeConfirmed==desk && Equipped()==gear, "handover before reconnect");
        var ledger=AtHandover(c);
        var before=DutyHistory();
        var careerBefore=c.FirstDutyClears?.ToArray();
        var storeBefore=c.ClientStore?.ClearedDuties?.Order().ToArray();
        Must(before.SequenceEqual([15,16,830]),"missing pre-reconnect duty history");
        var options=Get<Reimagined.OriginalFront.Args>(prior,"a");
        Must(options.StateDir==State && !new DirectoryInfo(State).Attributes.HasFlag(FileAttributes.ReparsePoint) &&
             !new FileInfo(Path.Combine(State,"careers.json")).Attributes.HasFlag(FileAttributes.ReparsePoint),
             "unexpected reconnect path");
        var close=typeof(Bridge).GetMethod("CloseFrontSession",BindingFlags.Instance|BindingFlags.NonPublic)!;
        Must(close.Invoke(prior,null) is true,"front session not closed");
        lifetime.Dispose();
        // Hold the zone constant so this test observes the delivery state. Nothing
        // is granted or re-equipped. The only input is the original test store.
        host=lifetime.Start(options with {Territory=area,ExplicitTerritory=true,AutoEngage=false,TestCareerLevel=0});
        Act(new JsonObject { ["type"]="hello" });
        Ready();
        Drive(false);
        var synced=Act(new JsonObject {["type"]="quest-sync"}).Last(x=>(string?)x["type"]=="quest-state");
        var active=synced["active"]!.AsArray().Single(x=>(int?)x?["quest"]==quest)!;
        var oldRuns=runs;
        runs=Get<RunService>(host,"runs");
        duty=Get<DutyHost>(host,"dutyHost");
        fields=Get<FieldWorlds>(host,"fields");
        quests=Get<QuestCatalog>(host,"quests");
        Must(!ReferenceEquals(host,prior) && !ReferenceEquals(oldRuns,runs) && actor==host.CharacterId &&
             Zone==area && (int?)active["seq"]==255 && (int?)active["reportTradeConfirmed"]==desk &&
             AtHandover(Read())==ledger && Equipped()==gear, "69412 delivery did not survive reconnect");
        var after=DutyHistory();
        bool retained=before.SequenceEqual(after);
        var careerAfter=Read().FirstDutyClears?.ToArray();
        var storeAfter=Read().ClientStore?.ClearedDuties?.Order().ToArray();
        Must(careerBefore!=null && careerBefore.SequenceEqual(before) && careerAfter!=null && careerAfter.SequenceEqual(after),
             "persistent first-duty ledger differs from duty sync");
        Proof.Add(new {signal="duty-state.cleared",before,after,retained,careerBefore,careerAfter,storeBefore,storeAfter,repeatAwardTested=false});
        Status.WriteLine($"{(retained?"PASS":"FAIL")} duty-state.cleared [{string.Join(',',before)}] -> [{string.Join(',',after)}]");
        Must(retained,"duty-state.cleared changed after reconnect");
        Must((storeBefore==null && storeAfter==null) || (storeBefore!=null && storeAfter!=null && storeBefore.SequenceEqual(storeAfter)),
             "store duty ledger changed during reconnect");
        reconnected=true;
        Proof.Add(new {reconnected=quest,zone=area,sameState=true,newBridge=true,confirmed=desk,paid=false,seq=255});
        Checkpoint("reconnected-69412",quest,255);
        return host;
    }
#endif
}
