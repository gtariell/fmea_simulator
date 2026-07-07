#!/usr/bin/env python3
"""
Главный скрипт для запуска анализа надёжности и безопасности.
Загружает конфигурации, выполняет марковский анализ и Монте-Карло симуляцию
для трёх базовых сценариев (без защиты, стандартная надёжность, кибериммунная)
и их вариантов с деградацией связи и отказом кнопки «Стоп».
Результаты логируются в файл и формируется PDF-отчёт.
"""

import sys
import os
import yaml
import numpy as np
import logging
from datetime import datetime
from pprint import pformat

# Добавляем корневую папку в путь (для импорта модулей)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.markov_analyzer import compute_markov_metrics
from core.monte_carlo import run_monte_carlo
from report_generator import PDFReportGenerator

# Импортируем все сценарии
from scenarios import (
    s4_no_protection,
    s1_standard,
    s2_cyberimmune,
    s1_degraded_comm,
    s2_degraded_comm,
    s1_stop_failure,
    s2_stop_failure,
)


def load_config(yaml_path: str):
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def setup_logger():
    """Настраивает логирование в консоль и в файл с меткой времени."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_filename = f"лог-{timestamp}.txt"

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Удаляем существующие обработчики, чтобы не дублировать при повторных вызовах
    if logger.handlers:
        logger.handlers.clear()

    # Консольный обработчик (только сообщения, без времени)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(message)s')
    console_handler.setFormatter(console_formatter)

    # Файловый обработчик (с временем и уровнем)
    file_handler = logging.FileHandler(log_filename, encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s',
                                       datefmt='%Y-%m-%d %H:%M:%S')
    file_handler.setFormatter(file_formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return log_filename


def main():
    # Инициализация логгера
    log_filename = setup_logger()
    logging.info("=" * 80)
    logging.info("ЗАПУСК АНАЛИЗА ФУНКЦИОНАЛЬНОЙ БЕЗОПАСНОСТИ ПАК РО СБШ")
    logging.info(f"Время запуска: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logging.info("=" * 80)

    # Загружаем конфигурации
    try:
        failure_rates = load_config('config/failure_rates.yaml')
        mission_time = load_config('config/mission_time.yaml')
        logging.info("Конфигурация загружена успешно.")
        logging.info(f"Интенсивности отказов:\n{pformat(failure_rates)}")
        logging.info(f"Параметры времени: {mission_time}")
    except Exception as e:
        logging.error(f"Ошибка загрузки конфигурации: {e}")
        sys.exit(1)

    sim_hours = mission_time['simulation_hours']
    mission_hours = mission_time['shift']

    # Список сценариев для запуска
    scenarios = {
        'S0_no_protection': s4_no_protection.get_scenario,
        'S1_standard': s1_standard.get_scenario,
        'S2_cyberimmune': s2_cyberimmune.get_scenario,
        'S1_standard_degraded_comm': s1_degraded_comm.get_scenario,
        'S2_cyberimmune_degraded_comm': s2_degraded_comm.get_scenario,
        'S1_standard_stop_failure': s1_stop_failure.get_scenario,
        'S2_cyberimmune_stop_failure': s2_stop_failure.get_scenario,
    }

    logging.info(f"\nЗапуск симуляции для {len(scenarios)} сценариев...")

    # 1. Монте-Карло симуляция для всех сценариев
    logging.info("\n--- РЕЗУЛЬТАТЫ МОНТЕ-КАРЛО ({} прогонов, {} час) ---"
                 .format(1000, sim_hours))
    mc_results = {}
    for name, scenario_func in scenarios.items():
        logging.info(f"\nЗапуск сценария: {name}")
        config = scenario_func()
        res = run_monte_carlo(
            config,
            num_runs=1000,
            sim_time_hours=sim_hours,
            mission_hours=mission_hours,
            verbose=True
        )
        mc_results[name] = res
        logging.info(f"  PFH = {res['PFH']:.2e} 1/ч")
        logging.info(f"  MTTF_D = {res['MTTF_D_years']:.0f} лет")
        logging.info(f"  Вероятность опасного события за смену ({mission_hours} ч): {res['dangerous_prob_per_mission']:.2e}")

    # 2. Марковский анализ для компонента "computer" с разными RRF
    logging.info("\n--- АНАЛИТИЧЕСКИЙ РАСЧЁТ (МАРКОВСКИЕ ЦЕПИ) для компонента 'computer' ---")
    lam = failure_rates['computer']
    mttr = 0.5
    mu = 1.0 / mttr
    markov_results = {}
    for rrf in [1, 10, 100, 1000]:
        markov_res = compute_markov_metrics(lam, rrf, mu)
        markov_results[rrf] = markov_res
        logging.info(f"\nRRF = {rrf}:")
        logging.info(f"  P(опасное состояние) = {markov_res['P2']:.2e}")
        logging.info(f"  PFH = {markov_res['PFH']:.2e} 1/ч")
        logging.info(f"  MTTF_D = {markov_res['MTTF_D_years']:.0f} лет")

    # 3. Визуализация результатов (если установлен matplotlib)
    image_path = None
    try:
        import matplotlib.pyplot as plt
        names = list(mc_results.keys())
        pfh = [mc_results[n]['PFH'] for n in names]
        mttf = [mc_results[n]['MTTF_D_years'] for n in names]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        bars1 = ax1.bar(names, pfh, color='skyblue')
        ax1.set_yscale('log')
        ax1.set_ylabel('PFH (1/ч)')
        ax1.set_title('Вероятность опасного отказа в час')
        ax1.tick_params(axis='x', rotation=45, labelsize=8)
        ax1.grid(True, which='both', linestyle='--', alpha=0.7)

        bars2 = ax2.bar(names, mttf, color='lightgreen')
        ax2.set_ylabel('MTTF_D (лет)')
        ax2.set_title('Средняя наработка до опасного отказа')
        ax2.tick_params(axis='x', rotation=45, labelsize=8)
        ax2.grid(True, linestyle='--', alpha=0.7)

        plt.tight_layout()
        image_path = 'fmea_results.png'
        plt.savefig(image_path, dpi=150)
        logging.info(f"\nГрафик сохранён как '{image_path}'")
    except ImportError:
        logging.warning("Matplotlib не установлен – визуализация пропущена.")

    # 4. Генерация PDF-отчёта
    logging.info("\n--- ГЕНЕРАЦИЯ PDF-ОТЧЁТА ---")
    try:
        pdf_generator = PDFReportGenerator(
            log_file=log_filename,
            image_file=image_path,
            results=mc_results,
            markov_results=markov_results,
            scenario_names=list(scenarios.keys()),
            config={'failure_rates': failure_rates, 'mission_time': mission_time}
        )
        pdf_path = pdf_generator.generate()
        logging.info(f"PDF-отчёт сохранён: {pdf_path}")
    except Exception as e:
        logging.error(f"Ошибка при генерации PDF-отчёта: {e}")

    logging.info("\n" + "=" * 80)
    logging.info("АНАЛИЗ ЗАВЕРШЁН УСПЕШНО")
    logging.info("=" * 80)


if __name__ == "__main__":
    main()