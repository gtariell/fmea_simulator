def get_scenario():
    # отказ кнопки «Стоп» – убираем меру TwoChannel
    cfg = __import__('scenarios.s1_baseline', fromlist=['get_scenario']).get_scenario()
    for comp in cfg:
        if comp['name'] == 'estop':
            comp['mechanisms'] = []   # без защиты
    return cfg