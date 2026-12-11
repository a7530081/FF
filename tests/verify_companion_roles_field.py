"""Change one player's job between three complete field hordes and compare persistent AI identities."""
import argparse
import json
import socket
import tempfile
import time
from pathlib import Path

from verify_polyglot_http import Character,edit_fixture,host
from verify_tank_pull_field import choose


def careers(directory):
    save=directory/"careers.json"
    for attempt in range(12):
        try:
            envelope=json.loads(save.read_text("utf8"))
            return json.loads(envelope["payload"])["careers"]
        except (FileNotFoundError,PermissionError):
            if attempt==11:raise
            time.sleep(.04)


def permanent(directory,ids):
    saved=careers(directory)
    result={}
    for id in ids:
        person=saved[id]
        progress=person["progress"][person["selectedJobId"]]
        result[id]=dict(job=person["selectedJobId"],level=progress["level"],experience=progress["experience"],
            clears=person["dungeonClears"].get("field-horde.140",0),lastSettlement=person.get("lastSettlementRunId"))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server",type=Path)
    args=parser.parse_args()
    if args.server:host.DLL=args.server.resolve()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url=f"http://127.0.0.1:{sock.getsockname()[1]}"
    with tempfile.TemporaryDirectory(dir=host.PROJECT/"state/test-work",prefix="companion-roles-") as tmp:
        directory=Path(tmp)
        with host.serve(url,tmp):
            player=Character(url,"role-switching",name="璃奈")
        def enroll(state):
            career=state["careers"][player.id]
            for job,weapon in [("MRD","starter.mrd.axe"),("CNJ","starter.cnj.cane")]:
                career["unlockedJobs"].append(job)
                career["ownedEquipment"].append(weapon)
                career["preferredWeapons"][job]=weapon
            for job in ("THM","MRD","CNJ"):
                career["progress"][job]={"level":10,"experience":0}
        edit_fixture(directory,enroll)
        rounds=[]
        previous={}
        previous_names={}
        # CompanionPlanner (2026-12-05): the missing light-party roles, distinct damage jobs, never the leader's job twice.
        role_of={"MRD":"tank","GLA":"tank","WAR":"tank","PLD":"tank","CNJ":"healer","WHM":"healer"}
        for job,build,expected in [("THM","thm.foundation",["tank","healer","dps"]),
                ("MRD","mrd.foundation",["healer","dps","dps"]),("CNJ","cnj.foundation",["tank","dps","dps"])]:
            with host.serve(url,tmp):
                selected=player.command("job-select",jobId=job)
                assert selected["character"]["career"]["selectedJobId"]==job
                entry="field-horde" if selected["location"]=="field" else "field-horde-teleport"
                state=player.command(entry,buildId=build)
                members={m["actorId"]:m["jobId"] for m in state["members"] if m["isAi"]}
                assert sorted(role_of.get(j,"dps") for j in members.values())==sorted(expected),(job,members)
                dps=[j for j in members.values() if role_of.get(j,"dps")=="dps"]
                assert len(set(dps))==len(dps),(job,"damage companions repeat a job",members)
                display_names={m["actorId"]:m["name"] for m in state["members"]}
                assert display_names[player.id]=="璃奈"
                assert len(display_names)==4 and all(name.strip() for name in display_names.values())
                assert len(set(display_names.values()))==len(display_names),(job,"duplicate active names",display_names)
                for id in display_names.keys() & previous_names.keys():
                    assert display_names[id]==previous_names[id],(job,id,"retained member was renamed")
                previous_names.update(display_names)
                assert all(a["jobWeaponReady"] for a in state["combat"]["actors"])
                before=permanent(directory,members)
                for id in members.keys() & previous.keys():
                    assert before[id]==previous[id],("Previous companion changed at entry",id,previous[id],before[id])
                last_tick=0
                waves=set()
                deadline=time.monotonic()+130
                while time.monotonic()<deadline and state["character"]["run"]["phase"]=="active":
                    assert {m["actorId"]:m["name"] for m in state["members"]}==display_names,"Roster changed during combat"
                    waves.add(state["combat"]["encounterId"])
                    last_tick=state["combat"]["tick"]
                    choose(player,state)
                    time.sleep(.15)
                    state=player.state()
                assert state["character"]["run"]["phase"]=="completed" and len(waves)==3,(job,waves,last_tick)
                run_id=state["character"]["run"]["id"]
                settled=player.command("settle")
                assert settled["lastSettlement"]["cleared"]
                after=permanent(directory,members)
                for id in members:
                    assert after[id]["clears"]==before[id]["clears"]+1 and after[id]["lastSettlement"]!=before[id]["lastSettlement"]
                    assert (after[id]["level"],after[id]["experience"])>(before[id]["level"],before[id]["experience"])
                previous.update(after)
                rounds.append(dict(leaderJob=job,members=members,displayNames=display_names,before=before,
                    after=after,waves=sorted(waves),runId=run_id))
                print(job,sorted(display_names.values()),"cleared",flush=True)
        initial,second,third=[r["members"] for r in rounds]
        original_tank=next(id for id in initial if initial[id]=="MRD")
        original_healer=next(id for id in initial if initial[id]=="CNJ")
        original_damage=next(id for id in initial if role_of.get(initial[id],"dps")=="dps")
        assert original_tank not in second and original_tank in third
        assert original_healer in second and original_healer not in third
        added_damage=next(id for id in second if id not in initial)
        assert original_damage in second and original_damage in third and added_damage in third
        evidence={"passed":True,"route":"field-horde.140","player":player.id,
            "fixture":"Only the player's job unlocks, starting weapons and permanent levels were prepared. All companions, their levels, dungeon clears and IDs were generated by the running authority. The server was restarted between each field run.",
            "originalTank":original_tank,"originalHealer":original_healer,"originalDamage":original_damage,"additionalDamage":added_damage,
            "rounds":rounds}
        (host.PROJECT/"evidence/combat/companion-roles-field.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
