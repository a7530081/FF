using System.Text.Json;
using Reimagined.Runs;

internal static partial class Probe
{
    sealed partial class Session
    {
        // Only prepare a newly selected fixture after normal quest progression reaches the entry.
        int EquipPrivateDuty(Row row,int required)
        {
            var live=Field<Reimagined.OriginalFront.Args>(host,"a");
            Require(live.SelfTest && live.Port==0 && live.StateDir==isolated && !live.AutoEngage &&
                !host.InDuty && !host.Auto && Id=="probe-"+row.Id && visited.Contains(Id) && required>=0 &&
                row.Steps.Length>=3 && row.Steps[^3].Block=="instance-entry" && row.Steps[^2].Block=="instance-entry",
                "unsafe duty gear fixture "+row.Id);
            var role=Read();
            Require(role.SelectedJobId=="THM" && role.Progress["THM"].Level==row.Level &&
                role.ClientQuests is { } log && log.Active.Count==1 &&
                log.Active.GetValueOrDefault(row.Id)?.Seq==row.Steps[^3].Seq && !log.Completed.Contains(row.Id) &&
                role.RewardedQuestIds.Count==0,"wrong duty gear stage "+row.Id);
            static string Protected(Career c)=>JsonSerializer.Serialize(new {
                c.SelectedJobId,c.Progress,c.ActiveRunId,c.Gil,c.ClientQuests,c.RewardedQuestIds,c.FirstDutyClears
            });
            var before=Protected(role);
            var initial=runs.GetInventorySnapshot(Operation());
            Require(initial.Job=="THM" && initial.Level==row.Level,"wrong duty gear wearer");
            if(initial.ItemLevel>=required) return initial.ItemLevel;

            var catalog=Field<ItemCatalog>(runs,"items");
            var look=role.Appearance;
            var company=QuestRules.InitialCompany(role.ClientQuests!.Completed);
            var rewards=row.Rewards.Items.Concat(row.Rewards.Optional).Select(i=>i.Id).ToHashSet();
            var candidates=catalog.Rows.Values.Where(i=>i.IsEquipment && i.ItemLevel>0 &&
                i.LevelEquip>0 && i.LevelEquip<=row.Level && (i.GrandCompany==0 || i.GrandCompany==company) &&
                !rewards.Contains(i.Id) && catalog.UsableBy(i,"THM") && catalog.CanWear(i,look.RaceId,look.Gender) &&
                (i.Slots.Count==1 || i.Slots.All(k=>k is 11 or 12)) &&
                (i.Slots.Contains(0) ? i.Mag>0 && i.MainModel!=0 && i.Blocked.All(k=>k==1) : i.Blocked.Count==0))
                .OrderByDescending(i=>i.ItemLevel).ThenByDescending(i=>i.Mag)
                .ThenByDescending(i=>i.DefPhys+i.DefMag).ThenBy(i=>i.Id).ToArray();
            var worn=initial.Equipped.ToDictionary(e=>e.Slot,e=>catalog.Find(e.ItemId));
            var spare=initial.Slots.Where(s=>InvContainers.IsBag(s.Container) || InvContainers.IsArmoury(s.Container))
                .Where(s=>s.Condition>0 && s.Quantity==1).ToList();
            var issues=new List<string>();
            var actual=initial.ItemLevel;
            int Level(int slot)=>worn.GetValueOrDefault(slot)?.ItemLevel??0;
            ItemRow? Best(int slot,bool? two=null)=>candidates.FirstOrDefault(i=>i.Slots.Contains(slot) &&
                (two==null || i.TwoHanded==two) && (!i.Unique || worn.Values.All(x=>x?.Id!=i.Id)));

            void Wear(int slot,ItemRow item)
            {
                if(actual>=required) return;
                var old=worn.GetValueOrDefault(slot);
                var source=spare.FirstOrDefault(s=>s.ItemId==item.Id);
                if(source==null)
                {
                    var grant=runs.GrantItem(Operation(),item.Id,1).Result;
                    if(!grant.Accepted) { issues.Add($"{slot}/{item.Id}/grant/{grant.Reason}"); return; }
                    source=grant.Changed.Single(s=>s.ItemId==item.Id && s.Quantity==1);
                }
                else spare.Remove(source);
                var equipped=runs.InventoryOperate(Operation(),new InventoryRequest(old==null ? "move" : "exchange",
                    source.Container,source.Slot,1,item.Id,InvContainers.Equipped,slot,old==null ? 0 : 1,old?.Id??0));
                var result=equipped.Result;
                if(!result.Accepted) { issues.Add($"{slot}/{item.Id}/equip/{result.Reason}"); return; }
                Require(result.EquippedChanged && equipped.Job=="THM" && equipped.Level==row.Level &&
                    equipped.Equipped.Any(e=>e.Slot==slot && e.ItemId==item.Id),"unconfirmed duty gear "+item.Id);
                actual=result.ItemLevel;
                worn=equipped.Equipped.ToDictionary(e=>e.Slot,e=>catalog.Find(e.ItemId));
            }

            // Compare both hand slots together. Only the service decides the final average.
            var twoHand=Best(0,true);
            var oneHand=Best(0,false);
            var offHand=Best(1);
            var currentTwo=worn.GetValueOrDefault(0)?.TwoHanded==true;
            int main=currentTwo ? 0 : Level(0);
            int current=currentTwo ? 2*Level(0) : main+Level(1);
            int pair=Math.Max(main,oneHand?.ItemLevel??0)+Math.Max(Level(1),offHand?.ItemLevel??0);
            if(twoHand!=null && 2*twoHand.ItemLevel>current && 2*twoHand.ItemLevel>=pair)
                Wear(0,twoHand);
            else if(pair>current && (main>0 || oneHand!=null))
            {
                if(oneHand!=null && oneHand.ItemLevel>main) Wear(0,oneHand);
                if(offHand!=null && offHand.ItemLevel>Level(1) && worn.GetValueOrDefault(0)?.TwoHanded==false)
                    Wear(1,offHand);
            }

            // Pick the weaker ring first and re-evaluate uniqueness after each successful exchange.
            foreach(int slot in new[]{2,3,4,6,7,8,9,10,11,12}.OrderBy(s=>Level(s)))
            {
                if(actual>=required) break;
                var item=Best(slot);
                if(item==null && Level(slot)==0) issues.Add(InvContainers.SlotNames[slot]+"/no-eligible-item");
                else if(item!=null && item.ItemLevel>Level(slot)) Wear(slot,item);
            }

            var final=runs.GetInventorySnapshot(Operation());
            Require(final.ItemLevel==actual && Id=="probe-"+row.Id && !host.InDuty && Protected(Read())==before,
                "duty gear changed eligibility or payment "+row.Id);
            int gap=Math.Max(0,required-final.ItemLevel);
            if(gap>0 && issues.Count==0) issues.Add("eligible-gear-limit");
            var slots=final.Equipped.OrderBy(e=>e.Slot).Select(e=>$"{e.Slot}/{e.ItemId}/{Level(e.Slot)}");
            Progress.WriteLine($"PRIVATE GEAR quest={row.Id} THM/{row.Level} required={required} before={initial.ItemLevel} "+
                $"actual={final.ItemLevel} gap={gap} issues={string.Join(',',issues)} slots={string.Join(',',slots)}");
            return final.ItemLevel;
        }
    }
}
