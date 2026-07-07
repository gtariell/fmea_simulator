def get_scenario():
    # Берём кибериммунный сценарий S2
    cfg = __import__('scenarios.s2_cyberimmune', fromlist=['get_scenario']).get_scenario()
    # Убираем защиту для кнопки «Стоп»
    for comp in cfg:
        if comp['name'] == 'estop':
            comp['mechanisms'] = []
    return cfg