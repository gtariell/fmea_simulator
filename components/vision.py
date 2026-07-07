from core.failure_models import FailureModel
from core.safety_mechanisms import Ensemble

def create_vision(failure_rate: float = 2e-5, mttr: float = 0.5):
    return FailureModel(
        name="Vision",
        base_failure_rate=failure_rate,
        safety_mechanisms=[Ensemble()],
        mttr_hours=mttr
    )