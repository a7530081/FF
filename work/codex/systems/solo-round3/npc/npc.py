"""Proposed local service transaction. Actual fees, identity and permitted values come from a verified service."""
from copy import deepcopy
class Service:
    def __init__(self,enabled=False):
        self.enabled=enabled
        self.pending={}
        self.used=set()

    def preview(self,actor,token,kind,before,after,allowed,fee):
        if not self.enabled or kind not in ("hair","rename") or type(fee) is not int or fee<0:
            raise ValueError("service unavailable")
        if not actor or not token or token in self.used or actor in self.pending or not allowed(before,after):
            raise ValueError("invalid change")
        self.pending[actor]=(token,kind,deepcopy(before),deepcopy(after),fee)

    def finish(self,actor,token,confirm,characters,purses):
        request=self.pending.get(actor)
        if not self.enabled or not request or token!=request[0]:return False
        _,kind,before,after,fee=request
        if confirm:
            if characters[actor].get(kind)!=before or purses.get(actor,0)<fee:return False
            characters[actor][kind]=after
            purses[actor]-=fee
        self.used.add(token)
        del self.pending[actor]
        return True
