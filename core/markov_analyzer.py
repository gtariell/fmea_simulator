import numpy as np
from scipy.integrate import odeint

def markov_odes(y, t, lam_detect, lam_undetect, mu):
    """
    Система ОДУ для трёх состояний:
    y[0] = P0 (норма), y[1] = P1 (безопасный останов), y[2] = P2 (опасный отказ).
    """
    P0, P1, P2 = y
    dP0 = -(lam_detect + lam_undetect) * P0 + mu * P1
    dP1 = lam_detect * P0 - mu * P1
    dP2 = lam_undetect * P0
    return [dP0, dP1, dP2]

def compute_markov_metrics(lam_base: float, rrf: float, mu: float,
                           t_max: float = 100000.0) -> dict:
    """
    Аналитический расчёт для одного компонента.
    lam_base – базовая интенсивность отказов (1/час)
    rrf – общий коэффициент снижения риска для опасных отказов
    mu – интенсивность восстановления (1/MTTR)
    Возвращает стационарные вероятности и PFH.
    """
    # Допущение: 90% отказов обнаруживаемы, 10% – потенциально опасные
    lam_detect = lam_base * 0.9
    lam_undetect = lam_base * 0.1 / rrf if rrf > 0 else lam_base * 0.1

    t = np.linspace(0, t_max, 10000)
    y0 = [1.0, 0.0, 0.0]
    sol = odeint(markov_odes, y0, t, args=(lam_detect, lam_undetect, mu))
    P0_final, P1_final, P2_final = sol[-1]

    PFH = lam_undetect * P0_final
    return {
        'P0': P0_final,
        'P1': P1_final,
        'P2': P2_final,
        'PFH': PFH,
        'MTTF_D_hours': 1.0 / PFH if PFH > 0 else np.inf,
        'MTTF_D_years': 1.0 / (PFH * 8760) if PFH > 0 else np.inf,
    }