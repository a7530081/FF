"""Render only two values explicitly returned by a supported native GetTodoArgs arm."""
import json
from pathlib import Path

_TABLE = json.loads(Path(__file__).with_name("args.json").read_bytes())

def objective_args(quest, sequence, objective, state, *, seq_zero=None, enabled=False, item_counts=None):
    if enabled is not True or any(type(v) is not int for v in (quest,sequence,objective,seq_zero)):
        return None
    if not (0 <= sequence <= 255 and 0 <= seq_zero <= 255):
        return None
    pair = _TABLE.get(str(quest),{}).get(str(objective))
    if pair is None:
        return None
    if sequence == seq_zero:
        return (0,0)
    def nibble(field):
        number = state.get(field) if type(state) is dict else None
        return number if type(number) is int and 0 <= number <= 15 else None
    def value(expr):
        if type(expr) is int:
            return expr
        if type(expr) is str:
            return nibble(expr)
        if "packed" in expr:
            low, high = (nibble(f) for f in expr["packed"])
            return None if low is None or high is None else low + 16 * high
        signature = tuple(expr["itemCount"])
        if type(item_counts) is not dict:
            return None
        # Python bool == int, so require both value and runtime type for every key component.
        for key, count in item_counts.items():
            if (type(key) is tuple and key == signature and all(type(a) is type(b) for a,b in zip(key,signature))
                    and type(count) is int and count >= 0):
                return count
        return None
    left,right = (value(e) for e in pair)
    if left is None or right is None:
        return None
    return left,right
