from core.failure_models import FailureModel
from core.safety_mechanisms import PowerMonitor

def create_power(failure_rate: float = 3e-5, mttr: float = 1.0):
    return FailureModel(
        name="Power",
        base_failure_rate=failure_rate,
        safety_mechanisms=[PowerMonitor()],
        mttr_hours=mttr
    )