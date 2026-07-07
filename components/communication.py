from core.failure_models import FailureModel
from core.safety_mechanisms import Timeout

def create_communication(failure_rate: float = 1e-4, mttr: float = 0.5):
    return FailureModel(
        name="Communication",
        base_failure_rate=failure_rate,
        safety_mechanisms=[Timeout()],
        mttr_hours=mttr
    )