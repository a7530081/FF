using R=Reimagined.Runs.FixedQualityReview;
using System.Text.Json;
var all=JsonSerializer.Deserialize<Case[]>(File.ReadAllText("cases.json"))!;
int checks=0,denied=0,matched=0;
void Check(bool test){if(!test)throw new Exception("failure "+checks);checks++;}
foreach(var x in all){
    for(int choice=x.Options.Length==0?-1:0;choice<x.Options.Length;choice++){
        for(int mask=0;mask<(1<<x.Fixed.Length);mask++){
            var k=new R.Context(x.Quest,1,"test","op",choice);
            var expected=x.Fixed.Select((r,i)=>r with {Quality=(mask&(1<<i))!=0}).ToList();
            if(choice>=0)expected.Add(x.Options[choice]);
            var changes=x.Fixed.Concat(x.Options).Select(r=>{
                var item=expected.SingleOrDefault(a=>a.Item==r.Item);
                return new R.Delta(r.Item,7,7+(item?.Quality==false?r.Count:0),3,3+(item?.Quality==true?r.Count:0));
            }).Reverse().ToArray();
            var obs=new R.Observation(k,true,false,true,changes);
            void Reject(R.Observation? value){
                Check(R.Match(k,value,true)==null);denied++;
            }
            Check(R.Match(k,obs)==null);
            Reject(null);Reject(obs with {Settled=null});Reject(obs with {Cancelled=true});Reject(obs with {Isolated=null});
            Reject(obs with {Key=k with {Attempt=2}});Reject(obs with {Key=k with {Actor="other"}});
            Reject(obs with {Key=k with {Operation="old"}});Reject(obs with {Key=k with {Choice=99}});
            Reject(obs with {Changes=changes[..^1]});Reject(obs with {Changes=[..changes,changes[0]]});
            foreach(var d in changes){
                void Wrong(R.Delta bad)=>Reject(obs with {Changes=changes.Select(y=>y==d?bad:y).ToArray()});
                Wrong(d with {Item=41759});Wrong(d with {Before=-1});Wrong(d with {HighAfter=-1});
                Wrong(d with {After=d.After+1});Wrong(d with {HighAfter=d.HighAfter+1});
                Wrong(d with {After=8,HighAfter=4});

            }
            if(choice>=0){
                var opt=x.Options[choice];
                Reject(obs with {Changes=changes.Select(d=>d.Item==opt.Item?d with {
                    After=7+(opt.Quality==true?opt.Count:0),HighAfter=3+(opt.Quality==false?opt.Count:0)}:d).ToArray()});
            }
            var got=R.Match(k,obs,true);
            Check(got!=null && got.SequenceEqual(expected));matched++;
        }
    }
}
Console.WriteLine(JsonSerializer.Serialize(new{checks,matched,denied,quests=all.Length}));
record Case(int Quest,R.Row[] Fixed,R.Row[] Options);
