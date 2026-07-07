from core.failure_models import FailureModel
from core.safety_mechanisms import SafetyMechanism

class GNSS_IMU_Fusion(SafetyMechanism):
    """Мера: комбинирование GNSS и IMU с фильтром Калмана."""
    def __init__(self):
        super().__init__("GNSS_IMU_Fusion", rrf=50, success_prob=0.98)

def create_navigation(failure_rate: float = 1e-5, mttr: float = 0.5):
    return FailureModel(
        name="Navigation",
        base_failure_rate=failure_rate,
        safety_mechanisms=[GNSS_IMU_Fusion()],
        mttr_hours=mttr
    )