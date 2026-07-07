#!/usr/bin/env python3
"""
Главный скрипт для запуска анализа надёжности и безопасности.
Загружает конфигурации, выполняет марковский анализ и Монте-Карло симуляцию.
"""
import sys
import os
import yaml
import numpy as np
from pprint import pprint

# Добавляем корневую папку в путь (для импорта модулей)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.markov_analyzer import compute_markov_metrics
from core.monte_carlo import run_monte_carlo
from scenarios import s1_baseline, s2_degraded_comm, s3_stop_failure, s4_no_protection


def load_config(yaml_path: str):
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def main():
    # Загружаем конфигурации
    failure_rates = load_config('config/failure_rates.yaml')
    mission_time = load_config('config/mission_time.yaml')
    sim_hours = mission_time['simulation_hours']
    mission_hours = mission_time['shift']

    # Список сценариев для запуска
    scenarios = {
        'S1_baseline': s1_baseline.get_scenario,
        'S2_degraded_comm': s2_degraded_comm.get_scenario,
        'S3_stop_failure': s3_stop_failure.get_scenario,
        'S4_no_protection': s4_no_protection.get_scenario,
    }

    print("=" * 80)
    print("АНАЛИЗ ФУНКЦИОНАЛЬНОЙ БЕЗОПАСНОСТИ ПАК РО СБШ")
    print("=" * 80)

    # 1. Монте-Карло симуляция для всех сценариев
    print("\n--- РЕЗУЛЬТАТЫ МОНТЕ-КАРЛО ({} прогонов, {} час) ---".format(1000, sim_hours))
    mc_results = {}
    for name, scenario_func in scenarios.items():
        config = scenario_func()
        res = run_monte_carlo(config, num_runs=1000, sim_time_hours=sim_hours,
                              mission_hours=mission_hours)
        mc_results[name] = res
        print(f"\n{name}:")
        print(f"  PFH = {res['PFH']:.2e} 1/ч")
        print(f"  MTTF_D = {res['MTTF_D_years']:.0f} лет")
        print(f"  Вероятность опасного события за смену ({mission_hours} ч): {res['dangerous_prob_per_mission']:.2e}")

    # 2. Марковский анализ для компонента "computer" с разными RRF
    print("\n--- АНАЛИТИЧЕСКИЙ РАСЧЁТ (МАРКОВСКИЕ ЦЕПИ) для компонента 'computer' ---")
    lam = failure_rates['computer']
    mttr = 0.5
    mu = 1.0 / mttr
    for rrf in [1, 10, 100, 1000]:
        markov_res = compute_markov_metrics(lam, rrf, mu)
        print(f"\nRRF = {rrf}:")
        print(f"  P(опасное состояние) = {markov_res['P2']:.2e}")
        print(f"  PFH = {markov_res['PFH']:.2e} 1/ч")
        print(f"  MTTF_D = {markov_res['MTTF_D_years']:.0f} лет")

    # 3. (Опционально) визуализация – можно раскомментировать, если установлен matplotlib
    try:
        import matplotlib.pyplot as plt
        names = list(mc_results.keys())
        pfh = [mc_results[n]['PFH'] for n in names]
        mttf = [mc_results[n]['MTTF_D_years'] for n in names]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        ax1.bar(names, pfh, color='skyblue')
        ax1.set_yscale('log')
        ax1.set_ylabel('PFH (1/ч)')
        ax1.set_title('Вероятность опасного отказа в час')
        ax1.grid(True, which='both', linestyle='--', alpha=0.7)

        ax2.bar(names, mttf, color='lightgreen')
        ax2.set_ylabel('MTTF_D (лет)')
        ax2.set_title('Средняя наработка до опасного отказа')
        ax2.grid(True, linestyle='--', alpha=0.7)

        plt.tight_layout()
        plt.savefig('fmea_results.png', dpi=150)
        print("\nГрафик сохранён как 'fmea_results.png'")
    except ImportError:
        print("\nMatplotlib не установлен – визуализация пропущена.")


if __name__ == "__main__":
    main()