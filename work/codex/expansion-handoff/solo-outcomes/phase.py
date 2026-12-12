"""Read-only annotations of native DirectorSystemDefine values. There is no outcome field here."""
from dataclasses import dataclass

@dataclass(frozen=True)
class PhaseObservation:
    cfc: int
    director_sequence: int
    native_label: str

def describe_phase(cfc, sequence, supported_cfc, *, namespace, enabled=False):
    if not enabled or namespace!="DirectorSystemDefine" or type(cfc) is not int or type(sequence) is not int or cfc not in supported_cfc:
        return None
    labels={0:'SEQ_INITIALIZE',254:'SEQ_GAME_RESULT',255:'SEQ_TERMINATE'}
    if sequence not in labels:return None
    return PhaseObservation(cfc,sequence,labels[sequence])
