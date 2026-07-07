def get_scenario():
    # Берём кибериммунный сценарий S2
    cfg = __import__('scenarios.s2_cyberimmune', fromlist=['get_scenario']).get_scenario()
    # Увеличиваем интенсивность отказов связи в 10 раз
    for comp in cfg:
        if comp['name'] == 'comm':
            comp['failure_rate'] = 1e-3
    return cfg