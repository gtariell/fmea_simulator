def get_scenario():
    # ухудшение связи в 10 раз (λ = 1e-3)
    cfg = __import__('scenarios.s1_baseline', fromlist=['get_scenario']).get_scenario()
    for comp in cfg:
        if comp['name'] == 'comm':
            comp['failure_rate'] = 1e-3
    return cfg