"""
generate_failure_distribution.py
Генерирует функцию распределения времени до первого опасного отказа.
"""
import numpy as np
import matplotlib.pyplot as plt

def generate_failure_distribution(first_failure_times_s1,
                                 first_failure_times_s4,
                                 output_path='failure_distribution.png'):
    """Строит эмпирическую функцию распределения для двух сценариев."""
    fig, ax = plt.subplots(figsize=(10, 6))

    if first_failure_times_s1 and len(first_failure_times_s1) > 0:
        sorted_times = np.sort(first_failure_times_s1)
        y = np.arange(1, len(sorted_times)+1) / len(sorted_times)
        ax.step(sorted_times, y, label='S1 (с защитой)', linewidth=2)

    if first_failure_times_s4 and len(first_failure_times_s4) > 0:
        sorted_times = np.sort(first_failure_times_s4)
        y = np.arange(1, len(sorted_times)+1) / len(sorted_times)
        ax.step(sorted_times, y, label='S4 (без защиты)', linewidth=2)

    ax.set_xscale('log')
    ax.set_xlabel('Время до первого опасного отказа (ч)')
    ax.set_ylabel('Вероятность F(t)')
    ax.set_title('Функция распределения времени до первого опасного отказа')
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.legend()
    ax.axhline(y=0.5, color='red', linestyle=':', alpha=0.5, label='Медиана')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return output_path

if __name__ == '__main__':
    # Для теста генерируем случайные данные
    np.random.seed(42)
    s1 = np.random.exponential(10000, 500)
    s4 = np.random.exponential(100, 500)
    generate_failure_distribution(s1, s4)