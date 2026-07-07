def get_scenario():
    return [
        {'name': 'comm', 'failure_rate': 1e-4, 'mechanisms': [], 'mttr': 0.5},
        {'name': 'computer', 'failure_rate': 5e-5, 'mechanisms': [], 'mttr': 0.5},
        {'name': 'vision', 'failure_rate': 2e-5, 'mechanisms': [], 'mttr': 0.5},
        {'name': 'power', 'failure_rate': 3e-5, 'mechanisms': [], 'mttr': 1.0},
        {'name': 'estop', 'failure_rate': 1e-6, 'mechanisms': [], 'mttr': 2.0},
        {'name': 'bfs', 'failure_rate': 1e-5, 'mechanisms': [], 'mttr': 1.0},
        {'name': 'navigation', 'failure_rate': 1e-5, 'mechanisms': [], 'mttr': 0.5},
    ]