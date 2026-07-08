"""
generate_p2_rrf_graph.py
Генерирует зависимость стационарной вероятности опасного состояния P₂
от коэффициента снижения риска RRF при различных значениях среднего времени восстановления (MTTR).
Используется для визуализации влияния мер парирования на функциональную безопасность.
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os

# Добавляем путь к корню проекта для импорта core.markov_analyzer
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from core.markov_analyzer import compute_markov_metrics


def generate_p2_rrf_graph(output_path='p2_vs_rrf.png'):
    """
    Строит график зависимости P₂ от RRF для различных значений MTTR.

    Параметры:
        output_path (str): путь для сохранения PNG-файла.

    Возвращает:
        str: путь к сохранённому файлу.
    """
    # Базовая интенсивность отказов для компонента 'computer' (из failure_rates.yaml)
    lam_base = 5e-5  # 1/час

    # Диапазон RRF (от 1 до 10000)
    rrfs = np.logspace(0, 4, 50)

    # Различные значения среднего времени восстановления (часы)
    mttrs = [0.1, 0.5, 1.0, 2.0, 5.0]

    fig, ax = plt.subplots(figsize=(10, 6))

    for mttr in mttrs:
        mu = 1.0 / mttr  # интенсивность восстановления
        p2_values = []
        for rrf in rrfs:
            res = compute_markov_metrics(lam_base, rrf, mu)
            p2_values.append(res['P2'])
        ax.plot(rrfs, p2_values, label=f'MTTR = {mttr} ч', linewidth=2)

    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('Коэффициент снижения риска RRF')
    ax.set_ylabel('Вероятность опасного состояния P₂')
    ax.set_title('Зависимость стационарной вероятности опасного отказа P₂ от RRF')
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.legend()

    # Добавляем ориентир для уровня SIL 3 (PFH ≈ 1e-6, что примерно соответствует P₂ ~ 1e-6)
    ax.axhline(y=1e-6, color='red', linestyle=':', linewidth=1.5, alpha=0.7)
    ax.text(1.5, 1.2e-6, 'Уровень SIL 3 (PFH ≈ 1e-6)', fontsize=8, color='red')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)

    return output_path


if __name__ == '__main__':
    generate_p2_rrf_graph()
    print("График P₂ vs RRF сохранён как 'p2_vs_rrf.png'")