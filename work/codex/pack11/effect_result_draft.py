"""Unwired draft: result envelopes only. No opcode, sockets or HP authority mutation."""
from dataclasses import dataclass,field
import heapq,itertools,math
@dataclass(order=True,frozen=True)
class PendingResult:
    due:float
    order:int
    target:tuple=field(compare=False)
    sequence:int=field(compare=False)
    hp:int=field(compare=False)
    max_hp:int=field(compare=False)
    mp:int=field(compare=False)
class ResultDraft:
    def __init__(self):self.queue=[];self.last={};self.counter=itertools.count();self.cancelled=set()
    def schedule(self,target,sequence,hp,max_hp,mp,now,delay):
        # target=(entity_id, incarnation), never a reusable spawn index.
        if not math.isfinite(now) or not math.isfinite(delay) or delay<0 or not 0<=hp<=max_hp or sequence<0:raise ValueError('invalid snapshot')
        due=max(now+delay,self.last.get(target,now));self.last[target]=due
        heapq.heappush(self.queue,PendingResult(due,next(self.counter),target,sequence,hp,max_hp,mp))
    def cancel(self,target):self.cancelled.add(target);self.last.pop(target,None)
    def ready(self,now):
        out=[]
        while self.queue and self.queue[0].due<=now:
            p=heapq.heappop(self.queue)
            if p.target not in self.cancelled:out.append(p)
        return out
