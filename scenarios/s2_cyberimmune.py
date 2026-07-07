def get_scenario():
    # Берём стандартный набор
    cfg = __import__('scenarios.s1_standard', fromlist=['get_scenario']).get_scenario()
    # Добавляем кибериммунные меры для критических компонентов
    for comp in cfg:
        if comp['name'] in ['computer', 'comm', 'bfs', 'navigation']:
            comp['mechanisms'].extend([
                {'name': 'CyberIsolation', 'rrf': 500, 'success_prob': 0.998},
                {'name': 'CommandVerification', 'rrf': 300, 'success_prob': 0.997},
                {'name': 'DataIntegrity', 'rrf': 200, 'success_prob': 0.995},
            ])
    return cfg