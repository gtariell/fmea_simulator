import numpy as np
from typing import List
from .safety_mechanisms import SafetyMechanism

class FailureModel:
    """
    Модель отказа компонента.
    Хранит базовую интенсивность λ и список мер безопасности.
    """
    def __init__(self, name: str, base_failure_rate: float,
                 safety_mechanisms: List[SafetyMechanism] = None,
                 mttr_hours: float = 0.5):
        self.name = name
        self.base_failure_rate = base_failure_rate  # λ, 1/час
        self.safety_mechanisms = safety_mechanisms or []
        self.mttr = mttr_hours                     # среднее время восстановления, час
        self._effective_rate = None

    @property
    def effective_failure_rate(self) -> float:
        """Учитывает снижение риска за счёт всех мер."""
        if self._effective_rate is None:
            if not self.safety_mechanisms:
                self._effective_rate = self.base_failure_rate
            else:
                total_rrf = np.prod([m.rrf for m in self.safety_mechanisms])
                self._effective_rate = self.base_failure_rate / total_rrf
        return self._effective_rate

    def get_time_to_failure(self) -> float:
        """Генерирует время до следующего отказа (экспоненциальное распределение)."""
        return np.random.exponential(1.0 / self.effective_failure_rate)

    def get_recovery_time(self) -> float:
        """Генерирует время восстановления (экспоненциальное с MTTR)."""
        return np.random.exponential(self.mttr)

    def apply_safety_mechanisms(self) -> bool:
        """
        Проверяет все меры. Отказ считается парированным,
        если хотя бы одна мера сработала (логика «ИЛИ»).
        """
        if not self.safety_mechanisms:
            return False
        for mech in self.safety_mechanisms:
            if mech.check():
                return True
        return False