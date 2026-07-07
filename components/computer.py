from core.failure_models import FailureModel
from core.safety_mechanisms import Watchdog

def create_computer(failure_rate: float = 5e-5, mttr: float = 0.5):
    return FailureModel(
        name="Computer",
        base_failure_rate=failure_rate,
        safety_mechanisms=[Watchdog()],
        mttr_hours=mttr
    )