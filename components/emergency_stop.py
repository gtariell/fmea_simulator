from core.failure_models import FailureModel
from core.safety_mechanisms import TwoChannel

def create_emergency_stop(failure_rate: float = 1e-6, mttr: float = 2.0):
    return FailureModel(
        name="EmergencyStop",
        base_failure_rate=failure_rate,
        safety_mechanisms=[TwoChannel()],
        mttr_hours=mttr
    )