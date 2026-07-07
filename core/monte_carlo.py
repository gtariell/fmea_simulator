import simpy
import numpy as np
from tqdm import tqdm
from typing import List, Dict
from .failure_models import FailureModel
from .system_state import SystemState

class MonteCarloSimulator:
    """
    Дискретно-событийная симуляция системы с несколькими компонентами.
    """
    def __init__(self, env: simpy.Environment, components: List[FailureModel]):
        self.env = env
        self.components = components
        self.state = SystemState.NORMAL
        self.dangerous_events = 0
        self.safe_stops = 0

        # Запускаем процессы для каждого компонента
        for comp in self.components:
            self.env.process(self._component_process(comp))

        # Мониторинг состояния (для сбора статистики времени)
        self.env.process(self._monitor())

    def _component_process(self, comp: FailureModel):
        """Процесс для одного компонента: ждёт отказ, обрабатывает, восстанавливается."""
        while True:
            # Ждём до отказа
            ttf = comp.get_time_to_failure()
            yield self.env.timeout(ttf)

            if self.state == SystemState.NORMAL:
                if comp.apply_safety_mechanisms():
                    # Отказ парирован → безопасный останов
                    self.state = SystemState.SAFE_STOP
                    self.safe_stops += 1
                    # Восстановление
                    recovery = comp.get_recovery_time()
                    yield self.env.timeout(recovery)
                    self.state = SystemState.NORMAL
                else:
                    # Опасный отказ
                    self.state = SystemState.DANGEROUS
                    self.dangerous_events += 1
                    # Восстановление после опасного (считаем, что система перезапускается)
                    recovery = comp.get_recovery_time()
                    yield self.env.timeout(recovery)
                    self.state = SystemState.NORMAL
            else:
                # Если система уже не в NORMAL, игнорируем новые отказы до восстановления
                pass

    def _monitor(self):
        """Опциональный сбор статистики времени пребывания в состояниях."""
        while True:
            yield self.env.timeout(1.0)  # проверяем каждый час

    def run(self, duration_hours: float) -> Dict:
        """Запускает симуляцию на заданное время и возвращает метрики."""
        self.env.run(until=duration_hours)
        return {
            'dangerous_events': self.dangerous_events,
            'safe_stops': self.safe_stops,
        }


def run_monte_carlo(component_configs: List[Dict], num_runs: int,
                    sim_time_hours: float, mission_hours: float,
                    verbose: bool = True) -> Dict:
    """
    Запускает серию прогонов Монте-Карло с отображением прогресса.
    """
    dangerous_counts = []
    safe_stop_counts = []

    # Итератор с прогресс-баром
    iterator = tqdm(range(num_runs), desc="Монте-Карло прогоны",
                    unit="прогон", ncols=80) if verbose else range(num_runs)

    for _ in iterator:
        env = simpy.Environment()
        components = []
        for cfg in component_configs:
            mechanisms = []
            for m_cfg in cfg.get('mechanisms', []):
                from .safety_mechanisms import SafetyMechanism
                mech = SafetyMechanism(
                    name=m_cfg['name'],
                    rrf=m_cfg.get('rrf', 1.0),
                    success_prob=m_cfg.get('success_prob', 1.0)
                )
                mechanisms.append(mech)
            comp = FailureModel(
                name=cfg['name'],
                base_failure_rate=cfg['failure_rate'],
                safety_mechanisms=mechanisms,
                mttr_hours=cfg.get('mttr', 0.5)
            )
            components.append(comp)

        sim = MonteCarloSimulator(env, components)
        res = sim.run(duration_hours=sim_time_hours)
        dangerous_counts.append(res['dangerous_events'])
        safe_stop_counts.append(res['safe_stops'])

    avg_dangerous = np.mean(dangerous_counts)
    total_time = sim_time_hours * num_runs
    PFH = avg_dangerous / total_time
    MTTF_years = 1.0 / (PFH * 8760) if PFH > 0 else np.inf
    dangerous_prob_mission = 1 - np.exp(-PFH * mission_hours)

    return {
        'avg_dangerous_per_run': avg_dangerous,
        'avg_safe_stops_per_run': np.mean(safe_stop_counts),
        'PFH': PFH,
        'MTTF_D_years': MTTF_years,
        'dangerous_prob_per_mission': dangerous_prob_mission,
    }