import numpy as np

class SafetyMechanism:
    """Базовый класс для меры парирования отказа."""
    def __init__(self, name: str, rrf: float = 1.0, success_prob: float = 1.0):
        self.name = name
        self.rrf = rrf                     # коэффициент снижения риска
        self.success_prob = success_prob   # вероятность срабатывания

    def check(self) -> bool:
        """Возвращает True, если мера успешно парирует отказ."""
        return np.random.random() < self.success_prob

class Timeout(SafetyMechanism):
    """Мера: таймаут связи → безопасный останов."""
    def __init__(self, timeout_sec: float = 1.0):
        super().__init__("Timeout", rrf=100, success_prob=0.99)

class Watchdog(SafetyMechanism):
    """Мера: аппаратный сторожевой таймер."""
    def __init__(self, period_ms: int = 100):
        super().__init__("Watchdog", rrf=100, success_prob=0.995)

class TwoChannel(SafetyMechanism):
    """Мера: двухканальная схема (резервирование)."""
    def __init__(self, channels: int = 2):
        # вероятность отказа обоих каналов = (1-0.999)^2
        super().__init__("TwoChannel", rrf=1000, success_prob=0.9999)

class PowerMonitor(SafetyMechanism):
    """Мера: мониторинг напряжения с предупреждением."""
    def __init__(self, threshold: float = 21.6):
        super().__init__("PowerMonitor", rrf=50, success_prob=0.98)

class Ensemble(SafetyMechanism):
    """Мера: ансамбль моделей компьютерного зрения."""
    def __init__(self, models: int = 2):
        super().__init__("Ensemble", rrf=10, success_prob=0.95)

class CyberIsolation(SafetyMechanism):
    """Изоляция недоверенных доменов: данные из внешней среды проходят через
    промежуточный фильтр, что предотвращает прямое воздействие на критическую логику."""
    def __init__(self):
        super().__init__("CyberIsolation", rrf=500, success_prob=0.998)

class CommandVerification(SafetyMechanism):
    """Верификация команд: проверка аутентичности и целостности каждой команды
    перед исполнением (цифровая подпись, временная метка)."""
    def __init__(self):
        super().__init__("CommandVerification", rrf=300, success_prob=0.997)

class DataIntegrityCheck(SafetyMechanism):
    """Контроль целостности данных: проверка контрольных сумм телеметрии,
    видеопотоков, параметров распознавания."""
    def __init__(self):
        super().__init__("DataIntegrity", rrf=200, success_prob=0.995)