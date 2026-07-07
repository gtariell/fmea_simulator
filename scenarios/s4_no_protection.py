def get_scenario():
    cfg = __import__('scenarios.s1_baseline', fromlist=['get_scenario']).get_scenario()
    for comp in cfg:
        comp['mechanisms'] = []
    return cfg