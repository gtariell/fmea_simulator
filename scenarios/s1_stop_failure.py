def get_scenario():
    # Берём стандартный сценарий S1
    cfg = __import__('scenarios.s1_standard', fromlist=['get_scenario']).get_scenario()
    # Убираем защиту для кнопки «Стоп»
    for comp in cfg:
        if comp['name'] == 'estop':
            comp['mechanisms'] = []  # без защиты
    return cfg