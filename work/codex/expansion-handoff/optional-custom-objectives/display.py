"""Read an authenticated player's custom ToDo return values. No progress mutation."""
import json
from pathlib import Path

ROWS=json.loads(Path(__file__).with_name("rows.json").read_bytes())


def display(character, quest, sequence, objective, snapshot, *, enabled=False):
    if enabled is not True or type(character) is not str or not character or type(snapshot) is not dict:
        return None
    if any(type(v) is not int for v in (quest,sequence,objective)) or not 0<=sequence<=255:
        return None
    if (snapshot.get("character"),snapshot.get("quest"),snapshot.get("sequence"))!=(character,quest,sequence):
        return None
    if type(snapshot.get("quest")) is not int or type(snapshot.get("sequence")) is not int:
        return None
    row=ROWS.get(str(quest))
    if row is None or objective!=row["objective"]:
        return None
    zero=snapshot.get("seqZero")
    if type(zero) is not int or not 0<=zero<=255:
        return None
    if sequence==zero:
        return 0,0
    # This is the actual result of GetCustomTodoWork(self) on the same handler.
    # The quest script does not choose a storage slot or index any work array.
    result=snapshot.get("selfGetCustomTodoWork")
    if type(result) is not tuple or len(result)!=2:
        return None
    if result==(None,None):
        return result
    current,required=result
    if type(current) is int and type(required) is int and 0<=current<=required==row["required"]:
        return result
    return None

