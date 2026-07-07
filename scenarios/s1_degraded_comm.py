def get_scenario():
    # Берём стандартный сценарий S1
    cfg = __import__('scenarios.s1_standard', fromlist=['get_scenario']).get_scenario()
    # Увеличиваем интенсивность отказов связи в 10 раз
    for comp in cfg:
        if comp['name'] == 'comm':
            comp['failure_rate'] = 1e-3  # было 1e-4
    return cfg