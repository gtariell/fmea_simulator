"""
generate_pfh_vs_lambda.py
Генерирует зависимость PFH от λ_CPU при различных RRF.
"""
import numpy as np
import matplotlib.pyplot as plt
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from core.markov_analyzer import compute_markov_metrics

def generate_pfh_vs_lambda(output_path='pfh_vs_lambda.png'):
    lam_range = np.logspace(-7, -3, 50)
    rrfs = [1, 10, 100, 1000]
    mttr = 0.5
    mu = 1.0 / mttr

    fig, ax = plt.subplots(figsize=(10, 6))
    for rrf in rrfs:
        pfh_values = []
        for lam in lam_range:
            res = compute_markov_metrics(lam, rrf, mu)
            pfh_values.append(res['PFH'])
        ax.plot(lam_range, pfh_values, label=f'RRF = {rrf}', linewidth=2)

    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('Интенсивность отказов вычислителя λ_CPU (1/ч)')
    ax.set_ylabel('PFH (1/ч)')
    ax.set_title('Зависимость PFH от λ_CPU при различных RRF Watchdog')
    ax.grid(True, linestyle='--', alpha=0.7)
    ax.legend()

    sil_levels = [(1e-4, 'SIL 1'), (1e-5, 'SIL 2'), (1e-6, 'SIL 3'), (1e-7, 'SIL 4')]
    for y, label in sil_levels:
        ax.axhline(y=y, color='red', linestyle=':', alpha=0.5)
        ax.text(lam_range[-1]*1.5, y*0.8, label, fontsize=8, color='red')

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    return output_path

if __name__ == '__main__':
    generate_pfh_vs_lambda()